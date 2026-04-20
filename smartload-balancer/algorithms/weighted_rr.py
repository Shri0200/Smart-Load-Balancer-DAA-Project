"""
algorithms/weighted_rr.py
--------------------------
Weighted Round Robin load balancer.

VMs with higher weights receive proportionally more tasks.
Example: VM-A weight=3, VM-B weight=1  →  sequence [A, A, A, B, A, A, A, B, …]

Implementation uses the classic "current weight" algorithm (Nginx-style smooth WRR)
which spreads tasks more evenly than a naive block approach.
"""

from models import VM, Cloudlet


class WeightedRoundRobinBalancer:
    """
    Smooth Weighted Round Robin.

    Each call to select_vm():
      1. Adds each VM's weight to its running `current_weight`.
      2. Picks the VM with the highest `current_weight`.
      3. Subtracts the total weight sum from the winner's `current_weight`.

    This ensures tasks are distributed in proportion to VM weights while
    spreading consecutive tasks across different VMs.
    """

    name = "Weighted Round Robin"

    def __init__(self, vms: list[VM]):
        self.vms          = vms
        self.total_weight = sum(vm.weight for vm in vms)
        # Maintain a per-VM running weight (separate from the VM object itself)
        self._curr_weights = {vm.vm_id: 0 for vm in vms}

    def select_vm(self, cloudlet: Cloudlet) -> VM:
        # Step 1 — increment every VM's current weight by its static weight
        for vm in self.vms:
            self._curr_weights[vm.vm_id] += vm.weight

        # Step 2 — select VM with highest current weight
        best = max(self.vms, key=lambda vm: self._curr_weights[vm.vm_id])

        # Step 3 — penalise winner by total weight (smooth distribution)
        self._curr_weights[best.vm_id] -= self.total_weight

        return best

    def reset(self):
        self._curr_weights = {vm.vm_id: 0 for vm in self.vms}
