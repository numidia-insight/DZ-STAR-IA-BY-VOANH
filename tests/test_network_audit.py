import unittest
from unittest.mock import patch,Mock
from collections import namedtuple
from server import network_audit
Addr=namedtuple("Addr","ip port")
Conn=namedtuple("Conn","laddr raddr status")
class NetworkAuditTests(unittest.TestCase):
    def test_snapshot(self):
        p=Mock(pid=42)
        p.children.return_value=[]
        p.net_connections.return_value=[Conn(Addr("127.0.0.1",7891),Addr("127.0.0.1",1234),"ESTABLISHED"),Conn(Addr("192.168.1.2",1234),Addr("192.168.1.3",443),"ESTABLISHED")]
        with patch.object(network_audit.psutil,"Process",return_value=p):
            r=network_audit.snapshot()
        self.assertEqual(r["non_loopback_count"],1)
        self.assertFalse(r["isolation_proven"])
