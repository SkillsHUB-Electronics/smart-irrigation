"""Train the tomato leaf model and export it to ONNX. Runs on a PC with a GPU, not on the Pi.

    python tools/train_model.py --data <folder outside the project>

<data> must contain plantvillage/{data.zip, color_train.txt, color_test.txt, leaf-map.json} and
plantdoc/{train,test}/<class folder>/. See docs/ai-model.md. Needs torch, torchvision,
onnx and Pillow. Writes model/tomato_leaf.onnx and .json, and the held-out images to
<data>/eval/ for tools/evaluate_model.py.
"""
import argparse
import hashlib
import json
import os
import random
import shutil
import time
import zipfile
from collections import Counter
from pathlib import Path

CLASSES = [  # id, shown name, PlantVillage folder, PlantDoc folder
    ("bacterial_spot", "Bacterial spot", "Tomato___Bacterial_spot", "Tomato leaf bacterial spot"),
    ("early_blight", "Early blight", "Tomato___Early_blight", "Tomato Early blight leaf"),
    ("late_blight", "Late blight", "Tomato___Late_blight", "Tomato leaf late blight"),
    ("leaf_mold", "Leaf mold", "Tomato___Leaf_Mold", "Tomato mold leaf"),
    ("septoria_leaf_spot", "Septoria leaf spot", "Tomato___Septoria_leaf_spot", "Tomato Septoria leaf spot"),
    ("spider_mites", "Spider mites", "Tomato___Spider_mites Two-spotted_spider_mite",
     "Tomato two spotted spider mites leaf"),
    ("target_spot", "Target spot", "Tomato___Target_Spot", None),
    ("yellow_leaf_curl_virus", "Yellow leaf curl virus", "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
     "Tomato leaf yellow virus"),
    ("mosaic_virus", "Mosaic virus", "Tomato___Tomato_mosaic_virus", "Tomato leaf mosaic virus"),
    ("healthy", "Healthy", "Tomato___healthy", "Tomato leaf"),
]
SIZE = 224
SEED = 1


def leaf_group(path, leaf_map):
    """Photos of the same physical leaf must stay on one side of a split."""
    folder, name = path.split("/")[-2:]
    key = name.replace("_final_masked", "").split("___")[-1].split("copy")[0]
    key = key.rsplit(".", 1)[0].strip().lower()
    found = leaf_map.get(key, [])
    if len(found) > 1:
        found = [f for f in found if folder in f]
    return found[0] if found else f"{folder}/{key}"


def plantvillage(data):
    """Extract the tomato colour images; return (train, val, test) lists of (file, label)."""
    root = data / "plantvillage"
    leaf_map = json.loads((root / "leaf-map.json").read_text(encoding="utf-8"))
    labels = {c[2]: i for i, c in enumerate(CLASSES)}
    out = data / "pv_tomato"
    splits = {}
    with zipfile.ZipFile(root / "data.zip") as archive:
        members = {}
        for name in archive.namelist():
            if "raw/color/" in name:
                members[name[name.index("raw/color/"):]] = name
        for split in ("train", "test"):
            lines = (root / f"color_{split}.txt").read_text(encoding="utf-8").splitlines()
            items = []
            for line in (s.strip() for s in lines):
                parts = line.split("/")
                if len(parts) != 4 or parts[2] not in labels:
                    continue
                label = labels[parts[2]]
                # file names from the archive are not trusted: use a hash
                target = out / split / CLASSES[label][0] / (hashlib.sha1(line.encode()).hexdigest()[:16] + ".jpg")
                if not target.exists():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(archive.read(members[line]))
                items.append((target, label, leaf_group(line, leaf_map)))
            splits[split] = items
    test_groups = {g for _, _, g in splits["test"]}
    train_all = [x for x in splits["train"] if x[2] not in test_groups]
    print(f"PlantVillage: dropped {len(splits['train']) - len(train_all)} train images sharing a leaf with test")
    groups = sorted({g for _, _, g in train_all})
    random.Random(SEED).shuffle(groups)
    val_groups = set(groups[:len(groups) // 10])
    return ([(f, y) for f, y, g in train_all if g not in val_groups],
            [(f, y) for f, y, g in train_all if g in val_groups],
            [(f, y) for f, y, _ in splits["test"]])


def picture_hash(path):
    """64-bit average hash, to find the same picture under two names."""
    from PIL import Image
    pixels = Image.open(path).convert("L").resize((8, 8)).tobytes()
    mean = sum(pixels) / 64
    return sum(1 << i for i, p in enumerate(pixels) if p > mean)


def plantdoc(data):
    """Return (train, val, test); train pictures that look like a test picture are removed."""
    splits = {}
    for split in ("train", "test"):
        items = []
        for label, (_, _, _, folder) in enumerate(CLASSES):
            if folder and (data / "plantdoc" / split / folder).is_dir():
                items += [(f, label) for f in sorted((data / "plantdoc" / split / folder).iterdir())]
        splits[split] = items
    test_hashes = [picture_hash(f) for f, _ in splits["test"]]
    seen, rest = [], []
    for f, y in splits["train"]:
        h = picture_hash(f)
        if all(bin(h ^ other).count("1") > 4 for other in test_hashes + seen):
            rest.append((f, y))
            seen.append(h)
    print(f"PlantDoc: dropped {len(splits['train']) - len(rest)} duplicate train images")
    rng, train, val = random.Random(SEED), [], []
    for label in range(len(CLASSES)):
        of_class = [x for x in rest if x[1] == label]
        rng.shuffle(of_class)
        cut = round(len(of_class) * 0.15)
        val += of_class[:cut]
        train += of_class[cut:]
    return train, val, splits["test"]


class Pictures:
    """Data set for torch's DataLoader; at module level so Windows can start worker processes."""

    def __init__(self, items, transform):
        self.items, self.transform = items, transform

    def __len__(self):
        return len(self.items)

    def __getitem__(self, i):
        from PIL import Image, ImageOps
        path, label = self.items[i]
        image = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        if max(image.size) > 800:
            image.thumbnail((800, 800))
        return self.transform(image).float(), label


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--epochs", type=int, default=12)
    parser.add_argument("--batch", type=int, default=64)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    os.environ["TORCH_HOME"] = str(args.data / "torch")

    import torch
    from torch import nn
    from torch.utils.data import DataLoader, WeightedRandomSampler
    from torchvision import models, transforms

    torch.manual_seed(SEED)
    random.seed(SEED)
    device = "cuda" if torch.cuda.is_available() else "cpu"

    pv_train, pv_val, pv_test = plantvillage(args.data)
    pd_train, pd_val, pd_test = plantdoc(args.data)
    for name, items in (("PV train", pv_train), ("PV val", pv_val), ("PV test", pv_test),
                        ("PlantDoc train", pd_train), ("PlantDoc val", pd_val), ("PlantDoc test", pd_test)):
        print(f"{name}: {len(items)} {sorted(Counter(y for _, y in items).items())}")

    augment = transforms.Compose([
        transforms.RandomResizedCrop(SIZE, scale=(0.5, 1.0)),
        transforms.RandomHorizontalFlip(), transforms.RandomVerticalFlip(),
        transforms.RandomRotation(30),
        transforms.RandomPerspective(0.2, p=0.3),
        transforms.ColorJitter(0.4, 0.4, 0.4, 0.03),
        transforms.RandomApply([transforms.GaussianBlur(5, (0.1, 2.0))], p=0.3),
        transforms.PILToTensor(),
    ])
    # the same preprocessing as disease.py: centre square, then resize
    plain = transforms.Compose([transforms.Lambda(_square), transforms.Resize((SIZE, SIZE)),
                                transforms.PILToTensor()])

    train = pv_train + pd_train
    count = Counter(y for _, y in train)
    # rare classes more often; field pictures (PlantDoc) count eight times
    weights = [count[y] ** -0.5 for _, y in pv_train] + [8 * count[y] ** -0.5 for _, y in pd_train]
    loader_args = dict(batch_size=args.batch, num_workers=args.workers, persistent_workers=args.workers > 0,
                       pin_memory=True)
    train_loader = DataLoader(Pictures(train, augment),
                              sampler=WeightedRandomSampler(weights, len(train)), **loader_args)
    val_loaders = {name: DataLoader(Pictures(items, plain), **loader_args)
                   for name, items in (("pv", pv_val), ("pd", pd_val))}

    net = models.mobilenet_v2(weights=models.MobileNet_V2_Weights.IMAGENET1K_V2)
    net.classifier[1] = nn.Linear(net.last_channel, len(CLASSES))

    class Model(nn.Module):
        """Takes RGB pixels 0-255, so the Pi needs no normalisation constants."""

        def __init__(self, net):
            super().__init__()
            self.net = net
            self.register_buffer("mean", torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1) * 255)
            self.register_buffer("std", torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1) * 255)

        def forward(self, x):
            return self.net((x - self.mean) / self.std)

    model = Model(net).to(device)

    def predict(loader):
        model.eval()
        scores, labels = [], []
        with torch.no_grad():
            for x, y in loader:
                scores.append(model(x.to(device)).softmax(1).cpu())
                labels.append(y)
        return torch.cat(scores), torch.cat(labels)

    loss_of = nn.CrossEntropyLoss(label_smoothing=0.05)
    optimiser = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=0.05)
    schedule = torch.optim.lr_scheduler.OneCycleLR(optimiser, 5e-4, total_steps=args.epochs * len(train_loader),
                                                   pct_start=0.15)
    best, best_state = -1.0, None
    for epoch in range(args.epochs):
        start = time.time()
        model.train()
        total = 0.0
        for x, y in train_loader:
            optimiser.zero_grad()
            loss = loss_of(model(x.to(device)), y.to(device))
            loss.backward()
            optimiser.step()
            schedule.step()
            total += loss.item()
        accuracy = {}
        for name, loader in val_loaders.items():
            scores, labels = predict(loader)
            accuracy[name] = (scores.argmax(1) == labels).float().mean().item()
        score = (accuracy["pv"] + accuracy["pd"]) / 2     # test sets are never used here
        print(f"epoch {epoch + 1}/{args.epochs} loss {total / len(train_loader):.3f} "
              f"val PV {accuracy['pv']:.4f} PlantDoc {accuracy['pd']:.4f} ({time.time() - start:.0f} s)", flush=True)
        if score > best:
            best, best_state = score, {k: v.cpu().clone() for k, v in model.state_dict().items()}
    model.load_state_dict(best_state)
    torch.save(best_state, args.data / "best.pt")

    # "not sure" threshold: smallest one with at least 80 % correct among accepted field validation pictures
    scores, labels = predict(val_loaders["pd"])
    confidence, guess = scores.max(1)
    threshold = 0.9
    for t in (0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9):
        kept = confidence >= t
        accuracy = (guess[kept] == labels[kept]).float().mean().item() if kept.any() else 0.0
        print(f"threshold {t}: accepted {int(kept.sum())}/{len(labels)}, correct {accuracy:.3f}")
        if accuracy >= 0.8:
            threshold = t
            break

    out = Path(__file__).resolve().parent.parent / "model"
    out.mkdir(exist_ok=True)
    export = nn.Sequential(model, nn.Softmax(1)).cpu().eval()
    torch.onnx.export(export, torch.zeros(1, 3, SIZE, SIZE), str(out / "tomato_leaf.onnx"),
                      opset_version=12, input_names=["image"], output_names=["scores"], dynamo=False)
    info = {
        "input_size": SIZE,
        "guide_fraction": 0.8,
        "min_confidence": threshold,
        "min_leaf_fraction": 0.15,
        "architecture": "MobileNetV2 (torchvision, ImageNet weights IMAGENET1K_V2), fine-tuned",
        "trained": time.strftime("%Y-%m-%d"),
        "training_images": {"plantvillage": len(pv_train), "plantdoc": len(pd_train)},
        "data": [
            "PlantVillage, https://huggingface.co/datasets/mohanty/PlantVillage, CC BY-SA 3.0",
            "PlantDoc, https://github.com/pratikkayal/PlantDoc-Dataset, CC BY 4.0",
        ],
        "classes": [{"id": c[0], "name": c[1]} for c in CLASSES],
    }
    (out / "tomato_leaf.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8", newline="\n")

    for name, items in (("plantvillage_test", pv_test), ("plantdoc_test", pd_test)):
        folder = args.data / "eval" / name
        shutil.rmtree(folder, ignore_errors=True)
        for path, label in items:
            (folder / CLASSES[label][0]).mkdir(parents=True, exist_ok=True)
            shutil.copy(path, folder / CLASSES[label][0] / path.name)
    print("done, threshold", threshold)


def _square(image):
    side = min(image.size)
    left, top = (image.width - side) // 2, (image.height - side) // 2
    return image.crop((left, top, left + side, top + side))


if __name__ == "__main__":
    main()
