
import random

class LottoGenerator:
    def __init__(self, history_set, weights):
        self.history_set = history_set
        self.weights = weights # dict {number: weight}
    
    def _weighted_sample_no_replacement(self, k=6):
        """
        Selects k distinct numbers using the stored weights.
        Since standard random.choices is with replacement, we simulate without replacement:
        Pick one, remove from pool, re-normalize (or just ignore), pick next.
        """
        # Create a pool of available numbers and their current weights
        pool = list(self.weights.keys())
        current_weights = list(self.weights.values())
        
        selected = []
        while len(selected) < k:
            # Pick one
            # random.choices returns a list
            pick = random.choices(pool, weights=current_weights, k=1)[0]
            
            selected.append(pick)
            
            # Remove from pool and weights for next iteration
            idx = pool.index(pick)
            pool.pop(idx)
            current_weights.pop(idx)
        
        return tuple(sorted(selected))

    def generate(self, games=5, attempts=100):
        """
        Generates multiple unique sets of 6 numbers.
        Retries if the generated set already exists in history or already generated.
        """
        results = []
        for _ in range(games):
            for _ in range(attempts):
                candidate = self._weighted_sample_no_replacement(6)
                if candidate not in self.history_set and candidate not in results:
                    results.append(candidate)
                    break
            else:
                raise RuntimeError("Failed to generate unique numbers after multiple attempts.")
        return results

    def get_recommended_numbers(self, games=5):
        return self.generate(games=games)
