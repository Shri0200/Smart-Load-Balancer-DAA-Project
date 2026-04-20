"""
algorithms/aco.py
------------------
Ant Colony Optimisation (ACO) load balancer.

In ACO, artificial "ants" lay pheromone trails on good paths.
Adapted for load balancing:

- Each VM has a pheromone level τ(vm).
- Each VM has a heuristic value η(vm) based on its current availability.
- An "ant" (incoming cloudlet) chooses a VM probabilistically:

      P(vm) = [τ(vm)^α × η(vm)^β] / Σ [τ(vm_i)^α × η(vm_i)^β]

- After assignment:
  * The chosen VM's pheromone is reinforced (good choice rewarded).
  * All pheromone values evaporate slightly each step (ρ decay).
  * If the chosen VM was fast/lightly loaded, reinforcement is stronger.

This models positive feedback loops similar to real ant colonies finding
optimal food paths.

Parameters (tunable)
---------------------
alpha  : pheromone influence weight  (default 1.0)
beta   : heuristic influence weight  (default 2.0)
rho    : evaporation rate 0–1        (default 0.1)
q      : pheromone deposit constant  (default 100)
"""

import math
import random
from models import VM, Cloudlet


class ACOBalancer:
    """Ant Colony Optimisation load balancer."""

    name = "Ant Colony Optimization"

    def __init__(
        self,
        vms:   list[VM],
        alpha: float = 1.0,
        beta:  float = 2.0,
        rho:   float = 0.1,
        q:     float = 100.0,
    ):
        self.vms   = vms
        self.alpha = alpha
        self.beta  = beta
        self.rho   = rho
        self.q     = q

        # Initialise all pheromone trails equally
        self._pheromone: dict[int, float] = {vm.vm_id: 1.0 for vm in vms}

    # ------------------------------------------------------------------
    # Heuristic: how attractive is this VM right now?
    # ------------------------------------------------------------------
    def _heuristic(self, vm: VM) -> float:
        """
        η(vm) = available_capacity / total_capacity
        (more free slots → higher heuristic).
        """
        free = max(1, vm.capacity - vm.current_load)
        return free / vm.capacity

    # ------------------------------------------------------------------
    # Core selection
    # ------------------------------------------------------------------
    def select_vm(self, cloudlet: Cloudlet) -> VM:
        # Evaporate pheromones (all VMs lose a fraction each step)
        for vm in self.vms:
            self._pheromone[vm.vm_id] = max(
                0.01,                                   # floor to avoid 0
                (1 - self.rho) * self._pheromone[vm.vm_id]
            )

        # Compute attractiveness scores
        scores = []
        for vm in self.vms:
            tau  = self._pheromone[vm.vm_id] ** self.alpha
            eta  = self._heuristic(vm)         ** self.beta
            scores.append(tau * eta)

        total = sum(scores)
        probabilities = [s / total for s in scores]

        # Probabilistic selection (roulette wheel)
        chosen = random.choices(self.vms, weights=probabilities, k=1)[0]

        # Deposit pheromone on chosen VM
        # Reinforcement is proportional to how underloaded the VM was
        # (better choice → stronger trail)
        deposit = self.q * self._heuristic(chosen)
        self._pheromone[chosen.vm_id] += deposit

        return chosen

    def reset(self):
        self._pheromone = {vm.vm_id: 1.0 for vm in self.vms}
