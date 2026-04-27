from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parent
    output_dir = root / "outputs" / "smoke"
    cmd = [
        sys.executable,
        "train.py",
        "--model_name_or_path",
        "sshleifer/tiny-gpt2",
        "--train_file",
        str(root / "example_data" / "train.jsonl"),
        "--validation_file",
        str(root / "example_data" / "valid.jsonl"),
        "--output_dir",
        str(output_dir),
        "--learning_rate",
        "1e-4",
        "--per_device_train_batch_size",
        "1",
        "--gradient_accumulation_steps",
        "1",
        "--num_train_epochs",
        "1",
        "--logging_steps",
        "1",
        "--save_steps",
        "2",
        "--eval_steps",
        "2",
        "--max_seq_length",
        "128",
        "--use_qlora",
        "false",
        "--resume_from_checkpoint",
        "false",
    ]
    subprocess.run(cmd, cwd=root, check=True)


if __name__ == "__main__":
    main()
