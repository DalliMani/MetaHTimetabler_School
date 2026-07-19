import pickle
import os
from typing import Tuple, Optional

def save_checkpoint(solution: list, cost: float, filename: str):
    """Saves the best solution found so far to a file."""
    try:
        with open(filename, "wb") as f:
            pickle.dump({"solution": solution, "cost": cost}, f)
        print(f"[Checkpoint] Saved best solution (cost={cost:.2f}) → {filename}")
    except Exception as e:
        print(f"[Checkpoint] Save failed: {e}")

def load_checkpoint(filename: str) -> Tuple[Optional[list], Optional[float]]:
    """Loads a solution from a checkpoint file."""
    if not os.path.exists(filename) or os.path.getsize(filename) == 0:
        return None, None
    try:
        with open(filename, "rb") as f:
            data = pickle.load(f)
        print(f"[Checkpoint] Loaded solution with cost={data['cost']:.2f}")
        return data["solution"], data["cost"]
    except Exception as e:
        print(f"[Checkpoint] Load failed ({e}). Starting fresh.")
        return None, None