"""Training shufflenet_v2_x1_0 dengan shared_config.json."""
from experiment_config import load_settings
from training_core import run_training

if __name__ == "__main__":
    run_training(load_settings("shufflenet_v2_x1_0"), entry_file=__file__)
