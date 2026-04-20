# Round robin algo:
from models import VM, Cloudlet


class RoundRobinBalancer:
    """
    Assigns tasks to VMs in strict rotation.

    State
    -----
    _index : points to the VM that will receive the *next* cloudlet
    """

    name = "Round Robin"

    def __init__(self, vms: list[VM]):
        self.vms = vms
        self._index = 0

    def select_vm(self, cloudlet: Cloudlet) -> VM:
        """Return the next VM in the round-robin sequence."""
        vm = self.vms[self._index]
        self._index = (self._index + 1) % len(self.vms)
        return vm

    def reset(self):
        self._index = 0
