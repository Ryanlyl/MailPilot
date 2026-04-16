from __future__ import annotations

import argparse
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Fine-tune a BERT-style model for email urgency classification.",
    )
    parser.add_argument("--dataset", required=True, help="CSV with `text` and `label`.")
    parser.add_argument(
        "--model-name",
        default="bert-base-uncased",
        help="Base checkpoint to fine-tune.",
    )
    parser.add_argument(
        "--output-dir",
        required=True,
        help="Directory to save the fine-tuned model.",
    )
    parser.add_argument("--epochs", type=int, default=3)
    args = parser.parse_args()

    try:
        from datasets import load_dataset
        from transformers import (
            AutoModelForSequenceClassification,
            AutoTokenizer,
            DataCollatorWithPadding,
            Trainer,
            TrainingArguments,
        )
    except ImportError as exc:
        raise RuntimeError(
            "Training dependencies are missing. Use `pip install -e .[ml]`."
        ) from exc

    dataset_path = Path(args.dataset)
    dataset = load_dataset("csv", data_files=str(dataset_path))
    label_names = sorted(set(dataset["train"]["label"]))
    label2id = {name: idx for idx, name in enumerate(label_names)}
    id2label = {idx: name for name, idx in label2id.items()}

    tokenizer = AutoTokenizer.from_pretrained(args.model_name)

    def preprocess(batch):
        encoded = tokenizer(batch["text"], truncation=True)
        encoded["labels"] = [label2id[label] for label in batch["label"]]
        return encoded

    tokenized = dataset["train"].map(preprocess, batched=True)
    split = tokenized.train_test_split(test_size=0.2, seed=42)
    model = AutoModelForSequenceClassification.from_pretrained(
        args.model_name,
        num_labels=len(label_names),
        id2label=id2label,
        label2id=label2id,
    )

    training_args = TrainingArguments(
        output_dir=args.output_dir,
        learning_rate=2e-5,
        per_device_train_batch_size=8,
        per_device_eval_batch_size=8,
        num_train_epochs=args.epochs,
        evaluation_strategy="epoch",
        save_strategy="epoch",
        logging_strategy="steps",
        logging_steps=10,
        load_best_model_at_end=True,
        report_to="none",
    )

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=split["train"],
        eval_dataset=split["test"],
        tokenizer=tokenizer,
        data_collator=DataCollatorWithPadding(tokenizer=tokenizer),
    )
    trainer.train()
    trainer.save_model(args.output_dir)
    tokenizer.save_pretrained(args.output_dir)


if __name__ == "__main__":
    main()
