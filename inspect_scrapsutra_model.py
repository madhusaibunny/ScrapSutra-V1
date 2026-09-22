"""Inspect the ScrapSutra TensorFlow/Keras model without making predictions.

This script only loads and reports model metadata. It does not modify the model,
run inference, retrain it, or write any project files.
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any


MODEL_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "models",
    "scrapsutra_model.keras",
)


def safe_shape(value: Any) -> Any:
    """Return a printable representation for Keras/TensorFlow shapes."""
    if value is None:
        return None
    try:
        if isinstance(value, (list, tuple)):
            return [safe_shape(item) for item in value]
        return tuple(value)
    except Exception:
        return str(value)


def get_shape(value: Any) -> Any:
    """Read a shape-like value without assuming a particular Keras version."""
    if value is None:
        return None
    try:
        return safe_shape(value.shape)
    except Exception:
        return safe_shape(value)


def get_layer_input_shape(layer: Any) -> Any:
    for attribute in ("input_shape",):
        try:
            value = getattr(layer, attribute)
            if value is not None:
                return safe_shape(value)
        except Exception:
            pass

    try:
        return safe_shape(layer.input.shape)
    except Exception:
        return None


def get_layer_output_shape(layer: Any) -> Any:
    for attribute in ("output_shape",):
        try:
            value = getattr(layer, attribute)
            if value is not None:
                return safe_shape(value)
        except Exception:
            pass

    try:
        return safe_shape(layer.output.shape)
    except Exception:
        return None


def get_activation(layer: Any) -> Any:
    try:
        activation = getattr(layer, "activation", None)
        if activation is None:
            return None
        return getattr(activation, "__name__", str(activation))
    except Exception:
        return None


def json_safe(value: Any) -> Any:
    """Convert model configuration values into JSON-printable values."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    try:
        return value.tolist()
    except Exception:
        return str(value)


def main() -> int:
    try:
        import tensorflow as tf
        from tensorflow.keras.models import load_model
    except Exception as error:
        print("ERROR: TensorFlow could not be imported.")
        print(f"{type(error).__name__}: {error}")
        return 1

    print(f"MODEL PATH: {MODEL_PATH}")

    if not os.path.isfile(MODEL_PATH):
        print(f"ERROR: Model file does not exist: {MODEL_PATH}")
        return 1

    try:
        # Required loading method. compile=False avoids compilation and does not
        # perform predictions or alter the saved model.
        model = load_model(MODEL_PATH, compile=False)
    except Exception as error:
        print("ERROR: The Keras model could not be loaded.")
        print(f"{type(error).__name__}: {error}")
        print("Full error:")
        import traceback

        traceback.print_exc()
        return 1

    input_shape = get_shape(getattr(model, "input", None))
    output_shape = get_shape(getattr(model, "output", None))

    try:
        inputs = list(model.inputs)
    except Exception:
        inputs = []

    try:
        outputs = list(model.outputs)
    except Exception:
        outputs = []

    input_dtype = getattr(getattr(model, "input", None), "dtype", None)
    output_dtype = getattr(getattr(model, "output", None), "dtype", None)

    input_dtype = str(input_dtype) if input_dtype is not None else "UNKNOWN"
    output_dtype = str(output_dtype) if output_dtype is not None else "UNKNOWN"

    layers = list(getattr(model, "layers", []))
    final_layer = layers[-1] if layers else None
    final_layer_type = type(final_layer).__name__ if final_layer else "UNKNOWN"
    final_activation = get_activation(final_layer) if final_layer else None
    final_activation = final_activation or "UNKNOWN"

    rescaling_layers = []
    for index, layer in enumerate(layers):
        if isinstance(layer, tf.keras.layers.Rescaling):
            rescaling_layers.append(
                {
                    "index": index,
                    "name": layer.name,
                    "scale": json_safe(getattr(layer, "scale", None)),
                    "offset": json_safe(getattr(layer, "offset", None)),
                }
            )

    number_of_classes = "UNKNOWN"
    if output_shape is not None:
        try:
            if isinstance(output_shape, tuple) and output_shape:
                last_dimension = output_shape[-1]
                if isinstance(last_dimension, int):
                    number_of_classes = last_dimension
        except Exception:
            pass

    print("\nMODEL INPUT")
    print(f"Input shape: {input_shape}")
    print(f"Input tensors: {len(inputs)}")

    print("\nMODEL OUTPUT")
    print(f"Output shape: {output_shape}")
    print(f"Output tensors: {len(outputs)}")
    print(f"Exactly 6 output classes: {number_of_classes == 6}")

    print("\nMODEL SUMMARY")
    model.summary()

    print("\nLAYER DETAILS")
    for index, layer in enumerate(layers):
        print(f"Layer {index}")
        print(f"  Name: {layer.name}")
        print(f"  Type: {type(layer).__name__}")
        print(f"  Input shape: {get_layer_input_shape(layer)}")
        print(f"  Output shape: {get_layer_output_shape(layer)}")
        print(f"  Activation: {get_activation(layer) or 'N/A'}")

    print("\nRESCALING LAYERS")
    if rescaling_layers:
        for item in rescaling_layers:
            print(f"  Layer {item['index']} ({item['name']})")
            print(f"    Scale: {item['scale']}")
            print(f"    Offset: {item['offset']}")
    else:
        print("  None found")

    print("\nFINAL LAYER")
    print(f"Type: {final_layer_type}")
    print(f"Activation: {final_activation}")

    print("\nMODEL METADATA/CONFIGURATION")
    metadata = getattr(model, "metadata", None)
    if metadata:
        print(json.dumps(json_safe(metadata), indent=2, sort_keys=True))
    else:
        print("Metadata: None available on loaded model")

    try:
        config = model.get_config()
        print("Configuration:")
        print(json.dumps(json_safe(config), indent=2, sort_keys=True))
    except Exception as error:
        print(f"Configuration unavailable: {type(error).__name__}: {error}")

    print("\nMODEL AUDIT RESULT")
    print(f"INPUT SHAPE: {input_shape}")
    print(f"OUTPUT SHAPE: {output_shape}")
    print(f"INPUT DTYPE: {input_dtype}")
    print(f"OUTPUT DTYPE: {output_dtype}")
    print(f"FINAL LAYER: {final_layer_type}")
    print(f"FINAL ACTIVATION: {final_activation}")
    print(f"RESCALING LAYERS: {json.dumps(rescaling_layers, sort_keys=True)}")
    print(f"NUMBER OF CLASSES: {number_of_classes}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
