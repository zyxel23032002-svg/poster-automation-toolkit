# Poster Automation Toolkit

Python scripts for validating print artwork, converting images to JPEG under size limits, and generating SEO metadata with the Gemini API.

## Scripts

- check_posters.py - checks image dimensions, aspect ratio, color mode (RGB), and file size.
- convert_to_jpg.py - converts .png, .webp, and .jpeg files to .jpg while keeping file size within limits.
- generate_seo.py - generates titles, descriptions, and search tags via Gemini (gemini-3.5-flash-lite) and saves results to CSV and a readable text file (ignored by Git).

## Setup

pip install pillow python-dotenv google-genai

Create a .env file in the project root (ignored by Git):
GEMINI_API_KEY=your_api_key_here
POSTERS_DIR=C:/path/to/posters

## Usage

python check_posters.py --dir "C:/path/to/posters"
python convert_to_jpg.py --dir "C:/path/to/posters" --delete-originals
python generate_seo.py --dir "C:/path/to/posters"
