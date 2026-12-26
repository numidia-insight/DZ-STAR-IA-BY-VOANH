"""Read-only socket snapshot; not a firewall or continuous packet capture."""
import ipaddress
import os
import psutil

def snapshot(pid=None):
    root=psutil.Process(pid or os.getpid())
    processes=[root,*root.children(recursive=True)]
    connections=[]
    incomplete=[]
    for p in processes:
        try:
            for c in p.net_connections(kind="inet"):
                remote=c.raddr
                local=c.laddr
                if remote:
                    try: external=not ipaddress.ip_address(remote.ip.split("%")[0]).is_loopback
                    except ValueError: external=True
                else: external=False
                connections.append({"pid":p.pid,"local":list(local) if local else None,"remote":list(remote) if remote else None,"status":c.status,"non_loopback_peer":external})
        except (psutil.AccessDenied,psutil.NoSuchProcess):
            incomplete.append(p.pid)
    return {"connections":connections,"non_loopback_count":sum(c["non_loopback_peer"] for c in connections),"incomplete_pids":incomplete,"scope":"server_process_tree_snapshot","isolation_proven":False}
