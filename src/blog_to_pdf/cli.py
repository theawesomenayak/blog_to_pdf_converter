#!/usr/bin/env python3
"""
Blog to PDF Converter - Command Line Interface
"""

import argparse
import sys
from pathlib import Path

from .converter import BlogToPDF


def cli():
    """Command line interface entry point"""
    parser = argparse.ArgumentParser(
        description="Convert blog posts or website pages to a single merged PDF book."
    )
    
    parser.add_argument(
        "url", 
        help="Base URL of the blog/website (e.g., https://example.com)"
    )
    
    parser.add_argument(
        "-o", "--output", 
        default="blog_pdfs",
        help="Output directory for PDFs (default: blog_pdfs)"
    )
    
    parser.add_argument(
        "--no-merge", 
        action="store_true", 
        help="Skip merging files into a single PDF"
    )

    args = parser.parse_args()

    print("=" * 60)
    print(f"  Blog to PDF Converter")
    print(f"  Target: {args.url}")
    print("=" * 60)
    print()

    converter = BlogToPDF(args.url, output_dir=args.output)
    converter.convert_all(merge=not args.no_merge)

    print("\n" + "=" * 60)
    print("  Done! 🎉")
    print("=" * 60)


if __name__ == "__main__":
    cli()
