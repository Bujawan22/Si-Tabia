"""Training squeezenet1_1 dengan shared_config.json."""
from experiment_config import load_settings
from training_core import run_training

if __name__ == "__main__":
    run_training(load_settings("squeezenet1_1"), entry_file=__file__)
