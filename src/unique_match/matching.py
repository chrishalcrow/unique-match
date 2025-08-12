import numpy as np
from numpy.random import randint
from copy import deepcopy
from spikeinterface.core import SortingAnalyzer
from pathlib import Path

class MatchComparison:

    def __init__(self, list_of_analyzers: list[SortingAnalyzer]):
        self.analyzers = list_of_analyzers
        self.num_analyzers = len(list_of_analyzers)

    def compute_scores(self):

        self.all_scores = {}

        for a in range(self.num_analyzers):
            self.all_scores[a] = {}
            for b in range(self.num_analyzers):
                if a != b:
                    self.all_scores[a][b] = compute_score(self.analyzers[a], self.analyzers[b])

    def get_matches(self):

        self.all_matches = {}
        self.MM = {}

        for a in range(self.num_analyzers):
            self.all_matches[a] = {}
            if self.MM.get(a) is None:
                self.MM[a] = {}
            for b in range(self.num_analyzers):
                if self.MM.get(b) is None:
                    self.MM[b] = {}
                if a != b:
                    self.all_matches[a][b] = get_best_matches(self.analyzers[a], self.analyzers[b])
                    self.MM[a][b], self.MM[b][a] = get_match_array(self.analyzers[a], self.analyzers[b], matches = self.all_matches[a][b])
        
    def compute_match_scores(self):

        self.match_scores = {}

        for a in range(self.num_analyzers):
            self.match_scores[a] = {}
            for b in range(self.num_analyzers):
                if a != b:
                    self.match_scores[a][b] = {}
                    num_units_1 = self.analyzers[a].get_num_units()
                    num_units_2 = self.analyzers[b].get_num_units()
                    self.match_scores[a][b] = np.zeros((num_units_1, num_units_2))
                    for unit_index in range(num_units_1):
                        self.match_scores[a][b][unit_index] = self.all_scores[a][b][unit_index,self.MM[a][b][unit_index]]

    def save(self, folder: str | Path):

        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=False)

        with open(folder / "analyzers.txt", "w") as f:
            for analyzer in self.analyzers:
                f.write(f"{str(analyzer.folder)}\n")

        for a in range(self.num_analyzers):
            for b in range(self.num_analyzers):
                if a != b:
                    np.save(file=folder / f"all_matches_{a}_{b}.npy", arr=self.all_matches[a][b])
                    np.save(file=folder / f"MM_{a}_{b}.npy", arr=self.MM[a][b])
                    np.save(file=folder / f"match_scores_{a}_{b}.npy", arr=self.match_scores[a][b])

def compute_score(
    analyzer_1: SortingAnalyzer, 
    analyzer_2: SortingAnalyzer,
    method = "template_similarity",
):

    templates_1 = analyzer_1.get_extension("templates").get_data()
    templates_2 = analyzer_2.get_extension("templates").get_data()

    num_units_1 = analyzer_1.get_num_units()
    num_units_2 = analyzer_2.get_num_units()

    scores = np.zeros((num_units_1, num_units_2))

    for i in range(num_units_1):
        for j in range(num_units_2):

            rel_templates = templates_1[i,:,:] - templates_2[j,:,:]
            scores[i,j] = -np.sqrt(np.sum(np.power(rel_templates,2)))

    return scores


def get_max_match(score, i, score_threshold):
    unit_scores = score[i,:]
    max_value = np.max(unit_scores)
    if max_value > score_threshold:
        return np.argmax(unit_scores)
    else:
        return -1

def get_best_matches(
    analyzer_1: SortingAnalyzer,
    analyzer_2: SortingAnalyzer,
    num_runs=100,
    score_threshold=-200+10_000,
):

    original_scores = compute_score(analyzer_1, analyzer_2)

    best_score = -10_000_000
    best_matches = {}

    num_units_1 = analyzer_1.get_num_units()

    for _ in range(num_runs):

        units = analyzer_1.sorting.ids_to_indices(analyzer_1.unit_ids)[randint(num_units_1, size=num_units_1)]

        matches = {}
        total_score = 0
        scores = deepcopy(original_scores)
        scores += 10_000
        for i in units:
            max_match = get_max_match(scores, i, score_threshold)
            total_score += scores[i, max_match]
            if max_match == -1:
                continue
            else:
                scores[:,max_match] = 0
                matches[i] = max_match
            
            if np.isclose(np.sum(scores),0):
                break

        if total_score > best_score:
            best_score = total_score
            best_matches = deepcopy(matches)

    return best_matches


def get_match_array(sa_1, sa_2, matches):

    M12 = np.zeros(sa_1.get_num_units(), dtype=int) - 1
    M21 = np.zeros(sa_2.get_num_units(), dtype=int) - 1

    for unit_id_1, unit_id_2 in matches.items():
        unit_index_1 = sa_1.sorting.id_to_index(unit_id_1)
        unit_index_2 = sa_2.sorting.id_to_index(unit_id_2)
        M12[unit_index_1] = unit_index_2
        M21[unit_index_2] = unit_index_1

    return M12, M21