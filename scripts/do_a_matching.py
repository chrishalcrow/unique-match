import spikeinterface.full as si
from unique_match import compute_score, get_best_matches, get_match_array, MatchComparison

sa_1 = si.load_sorting_analyzer("/Users/christopherhalcrow/Work/Harry_Project/derivatives/M25/D20/kilosort4_sa")
sa_2 = si.load_sorting_analyzer("/Users/christopherhalcrow/Work/Harry_Project/derivatives/M25/D21/kilosort4_sa")
sa_3 = si.load_sorting_analyzer("/Users/christopherhalcrow/Work/Harry_Project/derivatives/M25/D24/kilosort4_sa")

comparison = MatchComparison([sa_1, sa_2, sa_3])

comparison.compute_scores()
comparison.get_matches()
comparison.compute_match_scores()
comparison.save("triple_comparison")
