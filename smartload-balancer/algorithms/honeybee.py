"""
algorithms/honeybee.py
-----------------------
Honey Bee Foraging load balancer.

Inspired by how honeybees find and communicate about food sources:

- Each VM is treated as a "food source" with a *nectar amount* proportional
  to its available capacity (inverse of current load).
- A "scout bee" evaluates all VMs and probabilistically selects one,
  favouring higher-nectar (less-loaded) VMs.
- After selection the nectar value is updated to reflect the new load,
  and an "abandonment" mechanism prevents the algorithm from getting
  stuck on a source that has become depleted.

Key idea: tasks are NOT always sent to the least-loaded VM — instead
they're distributed with probability weighted by available capacity,
which adds a natural jitter that avoids thundering-herd oscillations.

Reference algorithm sketch
--------------------------
  nectar(vm) = max_capacity - current_load   (higher is better)
  P(vm)      = nectar(vm) / sum(nectar for all vms)
  select VM  ~ categorical distribution P
"""

import random
from models import VM, Cloudlet


class HoneyBeeBalancer:
    """
    Honey Bee Foraging load balancer.

    Parameters
    ----------
    vms              : list of VMs
    abandon_limit    : how many consecutive assignments to one VM before
                       it's temporarily penalised (simulates abandonment).
                       Default = 5.
    """

    name = "Honey Bee Foraging"

    def __init__(self, vms: list[VM], abandon_limit: int = 5):
        self.vms           = vms
        self.abandon_limit = abandon_limit

        # Track consecutive assignments per VM (for abandonment check)
        self._assign_streak: dict[int, int] = {vm.vm_id: 0 for vm in vms}
        # Abandonment penalty: temporarily reduces perceived nectar
        self._abandoned:     set[int]       = set()

    def _nectar(self, vm: VM) -> float:
        """
        Available nectar = free slots.
        Abandoned VMs get a fractional nectar to allow gradual recovery.
        """
        free = max(0, vm.capacity - vm.current_load)
        if vm.vm_id in self._abandoned:
            return free * 0.1   # heavily penalised but not zero
        return float(free) + 1e-6   # small epsilon so utilisation=100% still has a chance

    def select_vm(self, cloudlet: Cloudlet) -> VM:
        nectars     = [self._nectar(vm) for vm in self.vms]
        total       = sum(nectars)
        probabilities = [n / total for n in nectars]

        # Weighted random selection (scout bee decision)
        chosen = random.choices(self.vms, weights=probabilities, k=1)[0]

        # Update streak & abandonment
        for vm in self.vms:
            if vm.vm_id == chosen.vm_id:
                self._assign_streak[vm.vm_id] += 1
                if self._assign_streak[vm.vm_id] >= self.abandon_limit:
                    self._abandoned.add(vm.vm_id)
                    self._assign_streak[vm.vm_id] = 0  # reset after abandoning
            else:
                # Other VMs slowly recover from abandonment
                self._assign_streak[vm.vm_id] = max(
                    0, self._assign_streak[vm.vm_id] - 1
                )
                if vm.vm_id in self._abandoned and self._assign_streak[vm.vm_id] == 0:
                    self._abandoned.discard(vm.vm_id)

        return chosen

    def reset(self):
        self._assign_streak = {vm.vm_id: 0 for vm in self.vms}
        self._abandoned.clear()
