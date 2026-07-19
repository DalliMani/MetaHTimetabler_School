#The following is the result of a long session of coding in an informal repo where I tested and progressively built the repo. 
# As such, the commits in this will seem like they were pretty much pre-planned, because in a sense they are. Made a huge mess which is being converted into a formal repository with a decent structure.

# The proposed structure imo.
# /-----
#     main.py
#     /engine
#       will contain the metaheuristics and the whole solver thing.
#     /dataio
#       will contain the input of the problem, and the outputs, logs, and visualization.
#     /model
#       will contain the model of the problem we are solving, the metaheuristic model which says that
#       It is characterised by: initializing, tweaking, and fitness assessment. The idea is credits to Metaheuristic essentials.
#       Inspired by Genetic Algorithms, tweaking is divided into two categories, mutation and crossover.

#      The names of the folders were inspired by existing repos.

import time
from dataio.problem_data import read_problem_csv, read_config_toml, build_problem_context
from engine.solver import tabu_search
from dataio.visualizer import visualize_schedule

def main():
    #The important files and settings
    PROBLEM_CSV = "School_timetabling_problem_KVNAD.csv"
    CONFIG_TOML = "School_timetabling_config_KVNAD.toml"
    CHECKPOINT_FILE = "KVNAD_tabu_best_checkpoint.dat"
    LOADING_ENABLED = True

    print("=" * 60)
    print("  School Timetabling — Tabu Search")
    print("=" * 60)

    #Building context
    subjects = read_problem_csv(PROBLEM_CSV)
    config  = read_config_toml(CONFIG_TOML)
    context = build_problem_context(subjects, config)

    print(f"  Classes: {len(context.class_list)}  |  Slots: {context.slots}  |  Subjects: {len(subjects)}")
    print("=" * 60)

    #Running optimisation
    t0 = time.time()
    best_ind, best_pen, best_cost = tabu_search(
        context=context,
        max_iterations=1000,
        tabu_tenure=20,
        n_candidates=60,
        stagnation_limit=80,
        diversify_limit=160,
        aspiration_pct=0.90,
        checkpoint_file=CHECKPOINT_FILE if LOADING_ENABLED else None,
        loading_enabled=LOADING_ENABLED
    )
    elapsed = time.time() - t0

    #Print results
    print("\n"+"="*60)
    print(f"  Tabu Search finished in {elapsed:.1f}s")
    print(f"  Best cost : {best_cost:.2f}")
    print(f"  Penalties : T_Clash={best_pen[0]:.0f}  R_Clash={best_pen[1]:.0f}  "
          f"CT={best_pen[2]:.0f}  Load={best_pen[3]:.0f}  "
          f"Consec={best_pen[4]:.0f}  PDevn={best_pen[5]:.2f}  Custom={best_pen[6]:.0f}")
    print("=" * 60)

    visualize_schedule(best_ind, context)
    
if __name__ == "__main__":
    main()
