from __future__ import annotations

import argparse
import os
from datetime import datetime, timezone

from config import DEFAULT_MODEL_NAME, str_to_bool


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Submit Gemma LoRA training to Vertex AI.")
    parser.add_argument("--project_id", required=True)
    parser.add_argument("--region", default="us-central1")
    parser.add_argument("--bucket", required=True, help="GCS bucket URI, for example gs://your-gemma-bucket")
    parser.add_argument("--job_name", default=f"gemma4-mind2web-{timestamp()}")
    parser.add_argument("--machine_type", default="a2-highgpu-1g")
    parser.add_argument("--accelerator_type", default="NVIDIA_TESLA_A100")
    parser.add_argument("--accelerator_count", type=int, default=1)
    parser.add_argument("--container_image_uri", required=True)
    parser.add_argument(
        "--hf_token",
        default=os.getenv("HF_TOKEN"),
        help="Optional Hugging Face token for gated Gemma model access.",
    )

    parser.add_argument("--model_name_or_path", default=DEFAULT_MODEL_NAME)
    parser.add_argument("--train_file", default=None)
    parser.add_argument("--validation_file", default=None)
    parser.add_argument("--output_dir", default=None)
    parser.add_argument("--learning_rate", type=float, default=2e-4)
    parser.add_argument("--per_device_train_batch_size", type=int, default=1)
    parser.add_argument("--gradient_accumulation_steps", type=int, default=8)
    parser.add_argument("--num_train_epochs", type=float, default=1.0)
    parser.add_argument("--logging_steps", type=int, default=10)
    parser.add_argument("--save_steps", type=int, default=100)
    parser.add_argument("--eval_steps", type=int, default=100)
    parser.add_argument("--max_seq_length", type=int, default=2048)
    parser.add_argument("--use_qlora", type=str_to_bool, default=True)
    parser.add_argument("--resume_from_checkpoint", default="auto")
    parser.add_argument("--merge_adapter", type=str_to_bool, default=False)
    parser.add_argument(
        "--sync",
        type=str_to_bool,
        default=True,
        help="Wait for the Vertex AI job to finish when true.",
    )
    return parser.parse_args()


def timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")


def normalize_bucket(bucket: str) -> str:
    normalized = bucket.rstrip("/")
    if not normalized.startswith("gs://"):
        raise ValueError("--bucket must be a gs:// URI")
    return normalized


def build_container_args(args: argparse.Namespace) -> list[str]:
    bucket = normalize_bucket(args.bucket)
    train_file = args.train_file or f"{bucket}/mind2web/train.jsonl"
    validation_file = args.validation_file or f"{bucket}/mind2web/valid.jsonl"
    output_dir = args.output_dir or f"{bucket}/outputs/{args.job_name}"

    return [
        "--model_name_or_path",
        args.model_name_or_path,
        "--output_dir",
        output_dir,
        "--train_file",
        train_file,
        "--validation_file",
        validation_file,
        "--learning_rate",
        str(args.learning_rate),
        "--per_device_train_batch_size",
        str(args.per_device_train_batch_size),
        "--gradient_accumulation_steps",
        str(args.gradient_accumulation_steps),
        "--num_train_epochs",
        str(args.num_train_epochs),
        "--logging_steps",
        str(args.logging_steps),
        "--save_steps",
        str(args.save_steps),
        "--eval_steps",
        str(args.eval_steps),
        "--max_seq_length",
        str(args.max_seq_length),
        "--use_qlora",
        str(args.use_qlora).lower(),
        "--resume_from_checkpoint",
        args.resume_from_checkpoint,
        "--merge_adapter",
        str(args.merge_adapter).lower(),
    ]


def main() -> None:
    args = parse_args()
    from google.cloud import aiplatform

    bucket = normalize_bucket(args.bucket)
    aiplatform.init(project=args.project_id, location=args.region, staging_bucket=bucket)

    job = aiplatform.CustomContainerTrainingJob(
        display_name=args.job_name,
        container_uri=args.container_image_uri,
        command=["python", "train.py"],
    )
    run_kwargs = {
        "args": build_container_args(args),
        "environment_variables": build_environment_variables(args),
        "replica_count": 1,
        "machine_type": args.machine_type,
        "base_output_dir": f"{bucket}/vertex/{args.job_name}",
        "sync": args.sync,
    }
    if args.accelerator_count > 0:
        run_kwargs["accelerator_type"] = args.accelerator_type
        run_kwargs["accelerator_count"] = args.accelerator_count
    job.run(**run_kwargs)
    print(f"Submitted Vertex AI custom training job: {args.job_name}")


def build_environment_variables(args: argparse.Namespace) -> dict[str, str]:
    env: dict[str, str] = {
        "PYTHONUNBUFFERED": "1",
        "MODEL_NAME_OR_PATH": args.model_name_or_path,
    }
    if args.hf_token:
        env["HF_TOKEN"] = args.hf_token
    return env


if __name__ == "__main__":
    main()
