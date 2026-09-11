import random
import time
from collections import deque
from typing import List, Tuple, Optional

from model.foundation import Subject, ProblemContext
from engine.evaluator import weighted_cost, eval_timetable
from engine.operators import (
    create_individual, clone_individual, hybrid_repair
)
from engine.neighbourhood import generate_neighbours
from dataio.checkpoint import save_checkpoint, load_checkpoint

def tabu_search(
    context: ProblemContext,
    max_iterations: int = 2000,
    tabu_tenure: int = 20,
    n_candidates: int = 60,
    stagnation_limit: int = 80,
    diversify_limit: int = 160,
    aspiration_pct: float = 0.90,
    checkpoint_file: Optional[str] = None,
    loading_enabled: bool = True,
) -> Tuple[List[List[Subject | None]], Tuple[float, ...], float]:
    """
    Core Tabu Search engine.
    """
    
    best_solution, best_cost_loaded = (None, None)
    if checkpoint_file and loading_enabled:
        best_solution, best_cost_loaded = load_checkpoint(checkpoint_file)

    if best_solution is None:
        print("[Start] Building random initial solution …")
        current = create_individual(context)
        #hybrid_repair(current, context)
    else:
        current = clone_individual(best_solution)

    current_penalties = eval_timetable(current, context)
    current_cost      = weighted_cost(current_penalties)

    best_solution = clone_individual(current)
    best_penalties = current_penalties
    best_cost      = current_cost

    if best_cost_loaded is not None and best_cost_loaded < best_cost:
        print(f"[Start] Loaded checkpoint cost ({best_cost_loaded:.2f}) better than new random ({best_cost:.2f}).")
        # We need to re-evaluate the loaded solution to get its penalties
        best_penalties = eval_timetable(best_solution, context)
        best_cost = best_cost_loaded
        current = clone_individual(best_solution)
        current_cost = best_cost

    tabu_list   = deque(maxlen=tabu_tenure * 10)
    tabu_set    = set()

    stagnation  = 0
    diversify   = 0
    iter_no_imp = 0

    print(f"\n{'Iter':<6} {'Cur_Cost':<14} {'Best_Cost':<14} "
          f"{'T_Clash':<9} {'R_Clash':<9} {'CT_Pen':<8} "
          f"{'Load':<7} {'Consec':<8} {'PDevn':<8} {'Custom':<8} {'Status':<16}")
    print("-" * 100)

    try:
        for iteration in range(1, max_iterations + 1):
            status = "TS"

            neighbours = generate_neighbours(current, context, n_candidates)

            best_candidate      = None
            best_candidate_cost = float("inf")
            best_candidate_move = None
            best_candidate_pen  = None

            for move, neighbour in neighbours:
                pen  = eval_timetable(neighbour, context)
                cost = weighted_cost(pen)

                is_tabu   = move in tabu_set
                aspirated = is_tabu and cost < best_cost * aspiration_pct

                if (not is_tabu or aspirated) and cost < best_candidate_cost:
                    best_candidate      = neighbour
                    best_candidate_cost = cost
                    best_candidate_move = move
                    best_candidate_pen  = pen

            if best_candidate is None and neighbours:
                best_candidate_move, best_candidate = neighbours[0]
                best_candidate_pen = eval_timetable(best_candidate, context)
                best_candidate_cost = weighted_cost(best_candidate_pen)
                status = "FORCED"

            if best_candidate is not None:
                current      = best_candidate
                current_cost = best_candidate_cost

                if len(tabu_list) == tabu_list.maxlen:
                    evicted = tabu_list[0]
                    tabu_set.discard(evicted)
                tabu_list.append(best_candidate_move)
                tabu_set.add(best_candidate_move)

                if current_cost < best_cost:
                    best_solution  = clone_individual(current)
                    best_cost      = current_cost
                    best_penalties = best_candidate_pen
                    stagnation     = 0
                    iter_no_imp    = 0
                    status = "NEW BEST"
                else:
                    stagnation  += 1
                    iter_no_imp += 1

                # Stagnation -> Hybrid Repair
                if stagnation >= stagnation_limit:
                    status   = "REPAIR"
                    repaired = clone_individual(current)
                    #hybrid_repair(repaired, context)
                    rep_pen  = eval_timetable(repaired, context)
                    rep_cost = weighted_cost(rep_pen)
                    if rep_cost < current_cost:
                        current      = repaired
                        current_cost = rep_cost
                        if rep_cost < best_cost:
                            best_solution  = clone_individual(current)
                            best_cost      = rep_cost
                            best_penalties = rep_pen
                            status = "REPAIR+BEST"
                    stagnation = 0

                # Prolonged stagnation -> Random restart
                if iter_no_imp >= diversify_limit:
                    status       = "RESTART"
                    current      = create_individual(context)
                    hybrid_repair(current, context)
                    current_cost = weighted_cost(eval_timetable(current, context))
                    tabu_list.clear()
                    tabu_set.clear()
                    stagnation  = 0
                    iter_no_imp = 0

                # Logging
                bp = best_penalties
                print(f"{iteration:<6} {current_cost:<14.2f} {best_cost:<14.2f} "
                      f"{bp[0]:<9.0f} {bp[1]:<9.0f} {bp[2]:<8.0f} "
                      f"{bp[3]:<7.0f} {bp[4]:<8.0f} {bp[5]:<8.2f} {bp[6]:<8.0f} {status:<16}")

    except KeyboardInterrupt:
        print("\n[Interrupted] Saving best solution found so far …")

    if checkpoint_file:
        save_checkpoint(best_solution, best_cost, checkpoint_file)
        
    return best_solution, best_penalties, best_cost
