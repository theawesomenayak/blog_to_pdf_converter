"""
Core converter module for blog to PDF conversion.
"""

import logging
import re
import sys
from pathlib import Path
from typing import List, Optional, Set
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup, Tag
from PyPDF2 import PdfMerger
from datetime import datetime
from fpdf import FPDF

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


class BlogToPDF:
    """
    Convert blog posts to PDF with optional merging capability.
    
    Attributes:
        base_url (str): The root URL of the blog.
        output_dir (Path): Directory to save generated PDFs.
        urls (Set[str]): Set of unique blog post URLs found.
        generated_pdfs (List[Path]): List of successfully generated PDF paths.
    """

    def __init__(self, base_url: str, output_dir: str = "blog_pdfs"):
        """
        Initialize the converter.

        Args:
            base_url (str): The website URL to crawl.
            output_dir (str): Directory to save output files.
        """
        self.base_url = base_url.rstrip("/")
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.urls: Set[str] = set()
        self.generated_pdfs: List[Path] = []
        
        # Elements to remove from HTML before conversion
        self.selectors_to_remove = [
            "nav", "header.site-header", ".sidebar", ".comments", "footer",
            ".cookie-notice", ".social-share", ".related-posts", "#comments",
            "script", "style", "form", ".sharedaddy", ".jp-relatedposts",
            "iframe", ".ad", ".advertisement"
        ]

    def _normalize_url(self, url: str) -> str:
        """
        Normalize URL to ensure uniqueness.
        
        Args:
            url (str): The URL to normalize.
            
        Returns:
            str: The normalized URL.
        """
        parsed = urlparse(url)
        # Remove query parameters and fragments
        normalized = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
        # Remove trailing slash
        if normalized.endswith("/"):
            normalized = normalized[:-1]
        return normalized.lower()

    def get_all_blog_urls(self) -> List[str]:
        """
        Extract all blog post URLs using sitemaps and fallback crawling.
        
        Returns:
            List[str]: Sorted list of unique blog post URLs.
        """
        logger.info(f"🔍 Discovering blog posts for {self.base_url}...")

        # Try common sitemap locations
        sitemap_urls = [
            f"{self.base_url}/sitemap.xml",
            f"{self.base_url}/sitemap_index.xml",
            f"{self.base_url}/post-sitemap.xml",
            f"{self.base_url}/sitemap-posts.xml",
        ]

        found_in_sitemap = False
        for sitemap_url in sitemap_urls:
            if self._process_sitemap(sitemap_url):
                found_in_sitemap = True
                break

        if not found_in_sitemap:
            logger.info("  No sitemap found, falling back to crawling...")
            self._crawl_blog_links()

        logger.info(f"✓ Found {len(self.urls)} unique URLs total")
        return sorted(list(self.urls))

    def _process_sitemap(self, sitemap_url: str) -> bool:
        """
        Parse a sitemap or sitemap index.
        
        Returns:
            bool: True if sitemap was successfully parsed and contained URLs.
        """
        try:
            response = requests.get(sitemap_url, timeout=10)
            if response.status_code != 200:
                return False

            soup = BeautifulSoup(response.content, "xml")
            
            # Check for nested sitemaps (sitemap index)
            sitemaps = soup.find_all("sitemap")
            if sitemaps:
                logger.info(f"  Found sitemap index at {sitemap_url}, processing sub-sitemaps...")
                for sm in sitemaps:
                    loc = sm.find("loc")
                    if loc:
                        self._parse_single_sitemap(loc.text.strip())
                return True
            else:
                return self._parse_single_sitemap(sitemap_url, content=response.content)

        except Exception as e:
            logger.debug(f"  Sitemap {sitemap_url} check failed: {e}")
            return False

    def _parse_single_sitemap(self, sitemap_url: str, content: bytes = None) -> bool:
        """Parse a single flat sitemap."""
        try:
            if content is None:
                response = requests.get(sitemap_url, timeout=10)
                if response.status_code != 200:
                    return False
                content = response.content

            soup = BeautifulSoup(content, "xml")
            locs = soup.find_all("loc")
            
            initial_count = len(self.urls)
            for loc in locs:
                url = loc.text.strip()
                if self._is_blog_post(url):
                    self.urls.add(self._normalize_url(url))
            
            return len(self.urls) > initial_count

        except Exception as e:
            logger.warning(f"  Error parsing sitemap {sitemap_url}: {e}")
            return False

    def _is_blog_post(self, url: str) -> bool:
        """
        Determine if a URL is likely a blog post based on heuristics.
        """
        parsed = urlparse(url)
        path = parsed.path.lower()

        # Exclude common non-post pages
        exclude_terms = [
            "about", "contact", "privacy", "terms", "category", "tag", 
            "author", "search", "page", "feed", "wp-content", "wp-json", 
            "xmlrpc", "login", "register", "cart", "shop"
        ]

        if any(ex in path for ex in exclude_terms):
            return False

        # Exclude root/homepage
        if path in ["/", ""]:
            return False

        # Heuristics for blog posts:
        # 1. Contains date pattern (/2023/01/...)
        if re.search(r"/\d{4}/\d{2}/", path):
            return True
            
        # 2. Path is reasonably long and has depth (e.g. /post/my-title)
        if path.count("/") >= 2 and len(path) > 10:
            return True

        return False

    def _crawl_blog_links(self):
        """Crawl homepage for blog links as fallback."""
        try:
            response = requests.get(self.base_url, timeout=10)
            soup = BeautifulSoup(response.content, "html.parser")

            for link in soup.find_all("a", href=True):
                url = urljoin(self.base_url, link["href"])
                if url.startswith(self.base_url) and self._is_blog_post(url):
                    self.urls.add(self._normalize_url(url))
        except Exception as e:
            logger.error(f"✗ Error crawling homepage: {e}")

    def convert_to_pdf(self, url: str, index: int, total: int) -> bool:
        """
        Convert single URL to PDF with book-like formatting.
        """
        try:
            parsed = urlparse(url)
            # Create cleaner filename from path
            slug = parsed.path.strip("/").replace("/", "_") or "homepage"
            slug = re.sub(r"[^\w\-]", "_", slug)
            filename = f"{index:03d}_{slug}.pdf"
            filepath = self.output_dir / filename

            logger.info(f"[{index}/{total}] Converting: {url}")

            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, "html.parser")
            
            # Clean HTML
            for selector in self.selectors_to_remove:
                for element in soup.select(selector):
                    element.decompose()

            # Remove links but keep text
            for a in soup.find_all("a"):
                a.unwrap()

            # Extract Title
            title_tag = soup.find("h1")
            title_text = title_tag.get_text(strip=True) if title_tag else "Document"
            title_text = title_text[:150]

            # Find Main Content
            content = soup.find("article") or soup.find("main") or soup.find("body")
            if not content:
                logger.warning(f"  Could not find content for {url}")
                return False

            # PDF Setup
            pdf = FPDF(format="A4")
            pdf.set_auto_page_break(auto=True, margin=20)
            pdf.set_margins(20, 20, 20)
            pdf.add_page()

            # Font Setup
            self._setup_fonts(pdf)
            
            # Determine font family to use
            font_family = "NotoSans" if "NotoSans" in pdf.fonts else "Helvetica"
            fallback_font = "NotoSansHindi" if "NotoSansHindi" in pdf.fonts else None
            
            # Title Page
            pdf.set_font(font_family, size=24)
            # Use multi_cell for title to wrap
            try:
                pdf.multi_cell(0, 10, txt=title_text, align="C")
            except:
                # Fallback if title has unsupported chars
                pdf.set_font("Helvetica", size=24)
                pdf.multi_cell(0, 10, txt="Chapter " + str(index), align="C")
            
            pdf.ln(10)
            
            # Source URL
            pdf.set_font("Helvetica", size=10)
            pdf.set_text_color(100, 100, 100)
            pdf.cell(0, 5, txt=url, align="C", ln=True)
            pdf.set_text_color(0, 0, 0)
            pdf.ln(10)
            
            # Separator
            pdf.line(20, pdf.get_y(), 190, pdf.get_y())
            pdf.ln(10)

            # Recursive Content Processing
            self._process_content_node(content, pdf, font_family)

            # Save
            pdf.output(str(filepath))
            self.generated_pdfs.append(filepath)
            return True

        except Exception as e:
            logger.error(f"  ✗ Error converting {url}: {e}")
            return False

    def _setup_fonts(self, pdf: FPDF):
        """Register fonts with fallback support."""
        # Fonts are in a 'fonts' subdirectory relative to this file
        font_dir = Path(__file__).parent / "fonts"
        latin_font = font_dir / "NotoSans-Regular.ttf"
        hindi_font = font_dir / "NotoSansDevanagari-Regular.ttf"

        if latin_font.exists():
            pdf.add_font("NotoSans", style="", fname=str(latin_font))
            pdf.add_font("NotoSans", style="B", fname=str(latin_font))
        
        if hindi_font.exists():
            pdf.add_font("NotoSansHindi", style="", fname=str(hindi_font))
            
        if latin_font.exists() and hindi_font.exists():
            pdf.set_fallback_fonts(["NotoSansHindi"])

    def _process_content_node(self, element: Tag, pdf: FPDF, font_family: str):
        """Recursively process HTML elements and render to PDF."""
        if not element or isinstance(element, str):
            return

        # Block elements to render
        if element.name in ["p", "h1", "h2", "h3", "h4", "h5", "h6", "li", "blockquote"]:
            text = element.get_text(separator=" ", strip=True)
            if not text:
                return

            try:
                if element.name in ["h1", "h2"]:
                    pdf.ln(5)
                    pdf.set_font(font_family, size=16)
                    pdf.multi_cell(0, 8, txt=text)
                    pdf.ln(2)
                    pdf.set_font(font_family, size=11)

                elif element.name in ["h3", "h4", "h5", "h6"]:
                    pdf.ln(3)
                    pdf.set_font(font_family, size=13)
                    pdf.multi_cell(0, 7, txt=text)
                    pdf.ln(1)
                    pdf.set_font(font_family, size=11)

                elif element.name == "p":
                    pdf.set_font(font_family, size=11)
                    pdf.multi_cell(0, 6, txt=text)
                    pdf.ln(3)

                elif element.name == "blockquote":
                    pdf.ln(2)
                    pdf.set_margin(30)
                    pdf.set_font(font_family, size=10)
                    pdf.set_text_color(80, 80, 80)
                    pdf.multi_cell(0, 5, txt=text)
                    pdf.set_text_color(0, 0, 0)
                    pdf.set_font(font_family, size=11)
                    pdf.set_margin(20)
                    pdf.ln(2)
                
                elif element.name == "li":
                    pdf.set_font(font_family, size=11)
                    current_y = pdf.get_y()
                    pdf.set_x(25)
                    pdf.cell(5, 6, txt="•")
                    pdf.set_x(30)
                    pdf.multi_cell(0, 6, txt=text)

            except Exception as e:
                # Log but continue (don't crash content generation)
                pass
            return

        # Lists - recurse children
        if element.name in ["ul", "ol"]:
            pdf.ln(2)
            for child in element.children:
                self._process_content_node(child, pdf, font_family)
            pdf.ln(2)
            return

        # Containers - recurse children
        if element.name in ["div", "section", "article", "main", "body", "span", "a"]:
            for child in element.children:
                self._process_content_node(child, pdf, font_family)
            return
        
        # Generic recursion
        if hasattr(element, "children"):
            for child in element.children:
                self._process_content_node(child, pdf, font_family)

    def merge_pdfs(self, output_filename: str = None) -> Optional[Path]:
        """
        Merge all generated PDFs into one file and clean up.
        """
        if not self.generated_pdfs:
            logger.warning("❌ No PDFs to merge!")
            return None

        if output_filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_filename = f"blog_export_{timestamp}.pdf"

        output_path = self.output_dir / output_filename
        logger.info(f"\n📚 Merging {len(self.generated_pdfs)} PDFs into one file...")

        try:
            merger = PdfMerger()
            for pdf_path in sorted(self.generated_pdfs):
                merger.append(str(pdf_path))

            merger.write(str(output_path))
            merger.close()

            size_mb = output_path.stat().st_size / (1024 * 1024)
            logger.info(f"✅ Merged PDF created: {output_path} ({size_mb:.2f} MB)")

            # Cleanup
            logger.info("🧹 Cleaning up temporary files...")
            for pdf_path in self.generated_pdfs:
                try:
                    pdf_path.unlink()
                except Exception:
                    pass
            
            self.generated_pdfs = []
            return output_path

        except Exception as e:
            logger.error(f"❌ Error merging PDFs: {e}")
            return None

    def convert_all(self, merge: bool = True) -> int:
        """
        Main method to discover and convert all posts.
        """
        urls = self.get_all_blog_urls()
        if not urls:
            logger.warning("❌ No blog posts found!")
            return 0

        logger.info(f"\n📄 Converting {len(urls)} pages to PDF...\n")

        success_count = 0
        for i, url in enumerate(urls, 1):
            if self.convert_to_pdf(url, i, len(urls)):
                success_count += 1

        logger.info(f"\n✅ Complete! {success_count}/{len(urls)} PDFs generated")

        if merge and success_count > 0:
            self.merge_pdfs()

        return success_count
