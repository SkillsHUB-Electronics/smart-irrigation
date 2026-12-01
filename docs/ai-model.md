# Tomato leaf check

Offline disease check for **one tomato leaf** at a time, run on the Raspberry Pi 5 CPU with OpenCV.
It does **not** check stems or fruit, and it can be wrong. Treat a result as a hint to look closer,
not as a diagnosis, and never spray on the strength of it alone.

## Use

1. Start the camera and fill the dashed square with one leaf.
2. Press **Take Photo**. The photo is saved, the middle square (80 % of the frame height) is
   checked, and the result appears in the **AI Plant Analysis** card and in the event log.

| Shown | Meaning |
|---|---|
| Looks healthy / Possible disease | Confidence is at least 85 % |
| Not sure | Confidence is below 85 %; the closest class is shown but is not a result |
| No leaf found | Less than 15 % of the square has a leaf-like colour |
| Check failed | OpenCV or the model file is missing; the photo is still saved |

The "no leaf" test only looks at colour. Anything green, yellow or brown (a cloth, a hand, wood,
another plant) passes it and gets a tomato class, possibly with high confidence. The confidence is
the model's own score, not the probability of being right.

## Classes

Bacterial spot, early blight, late blight, leaf mold, Septoria leaf spot, spider mites, target spot,
yellow leaf curl virus, mosaic virus, healthy.

The model cannot say "something else": nutrient shortage, sunburn, insects other than spider mites
and other diseases are forced into one of these classes.

## Model

| | |
|---|---|
| Files | `model/tomato_leaf.onnx` (8.9 MB), `model/tomato_leaf.json` (classes, thresholds) |
| Network | MobileNetV2 from torchvision, ImageNet weights `IMAGENET1K_V2`, fine-tuned |
| Input | 224 × 224 RGB, pixel values 0–255 (normalisation and softmax are inside the model) |
| Trained | 2026-12-01 on a PC GPU, 12 epochs |
| Training images | 13,098 PlantVillage + 550 PlantDoc |

## Measured accuracy

Measured on the Raspberry Pi 5 (OpenCV 4.10) with `tools/evaluate_model.py`, on pictures not used for
training or for choosing the threshold. **Nothing has been measured with this system's own camera
or plants.**

| | PlantDoc test (web and field photos) | PlantVillage test (lab photos) |
|---|---|---|
| Pictures | 69 | 3,639 |
| Correct class | **63.8 %** | 99.4 % |
| Mean per-class accuracy | 65.7 % | 99.4 % |
| Pictures answered (confidence ≥ 85 %) | 39.1 % | 95.5 % |
| Correct when answered | 92.6 % | 99.9 % |
| Healthy vs. diseased, all pictures | 92.8 % | 100.0 % |
| Rejected as "no leaf" | 0 | 46 |
| Time per picture, model only | 26 ms | 20 ms |

**Expect the PlantDoc column, or worse, not the PlantVillage one.** PlantVillage shows single picked
leaves on a plain background under similar light, and models learn that setting as well as the
disease.

The PlantDoc test set is very small, so its numbers are rough (95 % intervals):

- correct class 63.8 %: about 52–74 %
- correct when answered 92.6 % (25 of 27): about 77–98 %
- healthy vs. diseased 92.8 %: about 84–97 %. 61 of the 69 pictures are diseased, so always
  answering "diseased" would already score 88 %.

PlantDoc test has no spider mite or target spot pictures, so there is **no field-like measurement**
for those two classes, and PlantDoc training has only 2 spider mite pictures and no target spot.

| Class (PlantDoc test) | Correct |
|---|---|
| Yellow leaf curl virus | 6 / 6 |
| Late blight | 8 / 10 |
| Bacterial spot | 6 / 9 |
| Leaf mold | 4 / 6 |
| Healthy | 5 / 8 |
| Early blight | 5 / 9 |
| Septoria leaf spot | 6 / 11 |
| Mosaic virus | 4 / 10 |

### How the splits were made

- PlantVillage: the data set's published train/test split. 5 training pictures that share a leaf
  with a test picture were removed; 10 % of the leaves were held out for validation.
- PlantDoc: its own test folder. 31 training pictures that look like a test or another training
  picture (8 × 8 average hash) were removed; 15 % were held out for validation (96 pictures).
- The 85 % threshold is the smallest tried value giving at least 80 % correct on the PlantDoc
  validation pictures (82 % there, 45 of 96 answered).

## Data, licenses and attribution

| Source | License as stated by the source |
|---|---|
| [PlantVillage](https://huggingface.co/datasets/mohanty/PlantVillage), tomato colour images. S. P. Mohanty, D. P. Hughes, M. Salathé, "Using deep learning for image-based plant disease detection", *Frontiers in Plant Science* 7:1419, 2016 | CC BY-SA 3.0 |
| [PlantDoc](https://github.com/pratikkayal/PlantDoc-Dataset), tomato folders. D. Singh, N. Jain, P. Jain, P. Kayal, S. Kumawat, N. Batra, "PlantDoc: a dataset for visual plant disease detection", CoDS-COMAD 2020 | CC BY 4.0 |
| [torchvision](https://github.com/pytorch/vision) MobileNetV2 weights, pretrained on ImageNet | torchvision code: BSD 3-Clause; ImageNet pictures are provided for non-commercial research |

No pictures from these sets are stored in this repository.

**License of the model file:** it was trained on share-alike data. Whether a trained model counts as
an adaptation of its training pictures is legally unsettled. To be careful, treat
`model/tomato_leaf.onnx` and `.json` as **CC BY-SA 3.0** with the attribution above, not as MIT like
the program code. Check the data and ImageNet terms yourself before any commercial use.

## Retrain

On a PC with an NVIDIA GPU, with all data **outside the project folder**:

```text
<data>/plantvillage/data.zip          from the Hugging Face repository above
<data>/plantvillage/color_train.txt   splits/color_train.txt
<data>/plantvillage/color_test.txt    splits/color_test.txt
<data>/plantvillage/leaf-map.json     leaf_grouping/leaf-map.json
<data>/plantdoc/train/Tomato*/        the tomato folders of PlantDoc
<data>/plantdoc/test/Tomato*/
```

Some PlantDoc file names are not valid on Windows; rename them or copy the folders on Linux.
The files used here: PlantDoc commit `5467f601`; `data.zip` SHA-256
`fba30c6a7965e49be94b47a62f8aff6cfb1c35c27f475f22092b56db41745e84`.

```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu126
```

```bash
pip install onnx
```

```bash
python tools/train_model.py --data <data>
```

Used: Python 3.12, torch 2.14.1, torchvision 0.29.1, onnx 1.23.2. The script writes `model/` and the
test pictures to `<data>/eval/`. Copy a test folder to the Pi and measure there:

```bash
python3 tools/evaluate_model.py <folder>
```

## Improving it with your own photos

The biggest gap is that the model has never seen this camera, this light or these plants. Collect
leaf photos with the system (`data/photos/tomato/`), have someone who knows tomato diseases label
them, and sort copies into folders named like the class ids in `model/tomato_leaf.json`.
`tools/evaluate_model.py` then measures the real accuracy. Adding them to training needs a small
change in `tools/train_model.py`. Stem problems need their own photos and a separate model.
