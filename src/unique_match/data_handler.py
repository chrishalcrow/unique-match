"""
Waveform Data Handler
Module for handling waveform data processing and management
"""

import spikeinterface.full as si
import numpy as np
import json
from typing import Dict, List, Optional
from dataclasses import dataclass
from pathlib import Path

@dataclass
class WaveformMatch:
    """Data class for storing waveform match information"""
    match_id: str
    waveforms: List[np.ndarray]



class WaveformDataHandler:
    """Handles loading, processing, and managing waveform matching results"""
    
    def __init__(self):
        self.matches: List[WaveformMatch]
        self.loaded_file: Optional[str] = None
    
    def load_from_file(self, file_path: str) -> bool:
        """
        Load waveform pairs from file
        Supports multiple formats: pickle, JSON, custom format
        """

        sa_dirs = [
            "/Users/christopherhalcrow/Work/Harry_Project/derivatives/M25/D20/kilosort4_sa",
            "/Users/christopherhalcrow/Work/Harry_Project/derivatives/M25/D21/kilosort4_sa",
            "/Users/christopherhalcrow/Work/Harry_Project/derivatives/M25/D24/kilosort4_sa"
        ]

        sa_list = []
        for sa_dir in sa_dirs:
            sa = si.load_sorting_analyzer(sa_dir)
            sa_list.append(sa)

        num_analyzers = len(sa_dirs)

        comparison_folder = Path("/Users/christopherhalcrow/Work/my_projects/unique_match/triple_comparison/")

        MM = {}
        compute_scores = {}
        for a in range(num_analyzers):
            MM[a] = {}
            compute_scores[a] = {}
            for b in range(num_analyzers):
                if a != b:
                    MM[a][b] = np.load(comparison_folder / f"MM_{a}_{b}.npy")
                    compute_scores[a][b] = np.load(comparison_folder / f"match_scores_{a}_{b}.npy")



        self.MM = MM
        self.compute_scores = compute_scores

        all_templates_list = []
        all_sparsity_list = []
        for sa in sa_list:
            all_templates_list.append(sa.get_extension("templates").get_data())
            all_sparsity_list.append(si.compute_sparsity(sa, num_channels=12, method="best_channels"))

        self.matches = {}
        for match_id, (unit_index_1) in enumerate(MM[0][1]):

            # unit_index_2 = MM[0][1][unit_index_1]
            # unit_index_3 = MM[0][2][unit_index_1]

            unit_index_2 = MM[0][1][match_id]
            unit_index_3 = MM[0][2][match_id]

            if -1 in [unit_index_2, unit_index_3]:
                #print("hi")
                continue
            else:
                unit_indicies = [match_id, unit_index_2, unit_index_3]

                all_sparse_templates = []
                for sparsity, dense_template, unit_index in zip(all_sparsity_list, all_templates_list, unit_indicies):

                    if unit_index != -1:
                        non_zero_indices = sparsity.unit_id_to_channel_indices[unit_index]
                        all_sparse_templates.append(np.transpose(dense_template[unit_index,:,non_zero_indices]))
                    else:
                        all_sparse_templates.append(np.zeros((90,6)))

                match = WaveformMatch(
                    match_id=match_id,
                    waveforms=np.array(all_sparse_templates),
                )

                self.matches[match_id] = match


    
    def get_matches_data(self, match_ids: List[str]) -> List[dict]:
        """Get full waveform data for specified matches"""

        result = []
        for match_index, match_id in enumerate(match_ids):

            match = self.matches[match_id]            
            result.append(match)

        return result
    