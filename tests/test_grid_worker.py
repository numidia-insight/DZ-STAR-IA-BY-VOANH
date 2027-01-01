import unittest
from server.grid_worker import validate
class WorkerTests(unittest.TestCase):
    def test_validation(self):
        job={"id":"a"*32,"kind":"text","model":"test","digest":"abc","prompt":"Bonjour","max_tokens":128}
        validate(job,{"test":"abc"})
        for changes in ({"kind":"shell"},{"digest":"wrong"},{"max_tokens":True},{"max_tokens":2049},{"prompt":"x"*16001},{"command":"whoami"}):
            with self.assertRaises(ValueError): validate({**job,**changes},{"test":"abc"})
        with self.assertRaises(ValueError): validate(job,{})
