# Blog to PDF Converter

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)

Convert an entire blog or website into a clean, book-formatted PDF eBook.

This tool automatically discovers blog posts, cleans up the HTML (removing sidebars, ads, popups), handles Unicode (including Hindi/Devanagari), and merges everything into a single, printable PDF file.

## Features

- 🔍 **Auto-Discovery**: Finds posts via sitemaps (`sitemap.xml`) or crawls the homepage.
- 📖 **Book Formatting**:
  - Generates a "Title Page" for each article.
  - Formats headings, paragraphs, blockquotes, and lists.
  - Strips hyperlinks for a clean reading experience.
- 🧹 **Smart Cleaning**: Removes navbars, footers, comments, ads, and "related posts" clutter.
- 🌐 **Unicode Support**: Built-in support for multiple languages (Latin & Devanagari/Hindi) using Google Noto fonts.
- 📦 **Zero-Config**: Works out of the box with `requests` and `fpdf2` (no heavy browser automation required).

## Installation

1. Clone the repository:

   ```bash
   git clone https://github.com/theawesomenayak/blog-to-pdf.git
   cd blog-to-pdf
   ```

2. Set up the environment:

   ```bash
   # Make the setup script executable
   chmod +x activate.sh

   # Setup virtual env and install package in editable mode
   source activate.sh
   pip install -e .
   ```

3. Download required fonts (One-time setup):
   ```bash
   blog2pdf-init
   ```

## Usage

You can run the tool directly using the installed command:

```bash
blog2pdf https://your-blog.com
```

Or via python module:

```bash
python -m blog_to_pdf.cli https://your-blog.com
```

### Options

```bash
usage: main.py [-h] [-o OUTPUT] [--no-merge] url

positional arguments:
  url                   Base URL of the blog/website

optional arguments:
  -h, --help            show this help message and exit
  -o OUTPUT, --output OUTPUT
                        Output directory (default: blog_pdfs)
  --no-merge            Skip merging files into a single PDF
```

## How It Works

1. **Discovery**: Checks common sitemap locations or crawls the homepage for links matching blog post patterns.
2. **Fetching**: Downloads HTML content using `requests`.
3. **Cleaning**: Uses `BeautifulSoup` to strip unwanted DOM elements.
4. **Rendering**: Uses `fpdf2` to render text, handling font fallback for non-Latin characters.
5. **Merging**: Combines individual PDFs using `PyPDF2`.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
