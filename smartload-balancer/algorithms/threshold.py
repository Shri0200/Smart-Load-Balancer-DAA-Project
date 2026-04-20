"""
algorithms/threshold.py
------------------------
Threshold-Based load balancer.

Each VM has an upper load threshold.  The balancer:
  1. Tries to assign to the least-loaded VM that is still *below* threshold.
  2. If ALL VMs are above threshold (overloaded), falls back to the
     globally least-loaded VM to prevent task rejection.

This mimics real cloud policies that avoid overloading nodes while still
guaranteeing every task gets placed somewhere.
"""

from models import VM, Cloudlet


class ThresholdBalancer:
    """
    Threshold-Based load balancer.

    Parameters
    ----------
    vms             : list of VMs in the datacenter
    upper_threshold : utilisation fraction (0–1) above which a VM is
                      considered overloaded.  Default = 0.80 (80 %).
    """

    name = "Threshold Based"

    def __init__(self, vms: list[VM], upper_threshold: float = 0.80):
        self.vms             = vms
        self.upper_threshold = upper_threshold

    def select_vm(self, cloudlet: Cloudlet) -> VM:
        # Candidate VMs: those currently below the threshold
        available = [vm for vm in self.vms
                     if vm.utilization < self.upper_threshold]

        if available:
            # Among under-threshold VMs, pick the one with the lowest load
            return min(available, key=lambda vm: vm.current_load)

        # Fallback: all VMs overloaded — pick globally least loaded
        return min(self.vms, key=lambda vm: vm.current_load)

    def reset(self):
        pass   # stateless beyond VM state
