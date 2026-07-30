from ultralytics import YOLO
import os

# Load the model once when the server starts
model = YOLO("yolov8n.pt")


def detect_objects(image_path: str):
    """
    Runs YOLO object detection on an image.
    Saves the annotated image in data/processed.
    Returns detected objects.
    """

    results = model(image_path)

    processed_dir = "data/processed"
    os.makedirs(processed_dir, exist_ok=True)

    annotated_path = os.path.join(
        processed_dir,
        os.path.basename(image_path)
    )

    results[0].save(filename=annotated_path)

    detections = []

    for box in results[0].boxes:
        cls = int(box.cls[0])
        conf = float(box.conf[0])

        detections.append({
            "class": model.names[cls],
            "confidence": round(conf, 3)
        })

    return {
        "processed_image": annotated_path,
        "detections": detections
    }