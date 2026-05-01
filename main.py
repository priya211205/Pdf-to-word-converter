import argparse
import sys
import os
from converter import LayoutAwareConverter

def main():
    parser = argparse.ArgumentParser(description="Layout-Aware PDF to Word Converter")
    parser.add_argument("input", help="Path to input PDF file")
    parser.add_argument("output", help="Path to output Word file (default: input.docx)", nargs="?")
    parser.add_argument("--high-accuracy", action="store_true", help="Enable high accuracy mode (includes OCR)")
    parser.add_argument("--debug", action="store_true", help="Enable debug mode (visualize blocks)")

    args = parser.parse_args()

    if not os.path.exists(args.input):
        print(f"Error: File not found: {args.input}")
        sys.exit(1)

    input_path = args.input
    output_path = args.output
    if not output_path:
        output_path = os.path.splitext(input_path)[0] + ".docx"

    print("Starting conversion...")
    converter = LayoutAwareConverter(
        input_path, 
        output_path, 
        high_accuracy=args.high_accuracy, 
        debug=args.debug
    )
    
    try:
        converter.convert()
        print("Success!")
    except Exception as e:
        print(f"An error occurred: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
