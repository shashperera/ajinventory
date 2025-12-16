## AJ Leather Shoes – Offline Inventory Chatbot

This project is an offline, web-based inventory chatbot designed for managing men’s leather shoe stock for AJ Leather Shoes.
The system uses code-based SKUs (for example, AJ035) and supports office and casual shoe categories.

The chatbot runs entirely on the local machine using a local Llama model via Ollama. No internet connection or paid APIs are required after setup.

# Features

Offline inventory chatbot

Code-based stock management (AJ035, AJ041, etc.)

Office and casual shoe categories

Natural language input

Local SQLite database

Web-based user interface

No cloud services or subscriptions

Technology Stack

AI model: Llama (via Ollama)

Backend: Python, Flask

Database: SQLite

Frontend: HTML, CSS, JavaScript

Platform: macOS, Linux, or Windows

Project Structure
inventory-bot/
├── app.py
├── inventory.db
└── static/
    └── index.html

Requirements

Python 3.9 or newer

Ollama installed

At least 8 GB RAM (16 GB recommended)

Installation
1. Install Ollama

Download and install Ollama from:

https://ollama.com


Pull the required model:

ollama pull llama3.2:3b

2. Set up Python environment
python3 -m venv .venv
source .venv/bin/activate
pip install flask

Running the Application
python app.py


Open a browser and go to:

http://127.0.0.1:5000

Usage Examples
Add Stock
add 10 AJ035 office size 9
received 5 AJ041 casual size 42

Remove or Sold Stock
sold 2 AJ035 size 9

Set Exact Quantity
set AJ035 office size 9 to 20

Search Inventory
search AJ035
search office

Low Stock Check
low stock under 5

Inventory Summary
summary


The summary command shows total stock and a breakdown by shoe type.

Database Schema

Database file: inventory.db
Table: stock

Column	Description
code	Shoe code (AJ035)
brand	AJ Leather Shoes
shoe_type	office or casual
size	Shoe size
qty	Quantity
note	Optional description
Offline Operation

The application runs completely offline after initial setup

All data is stored locally

The AI model runs on the local machine

No external network calls are made

Troubleshooting
Ollama not responding
ollama run llama3.2:3b

Database issues

Delete the database file and restart the app:

rm inventory.db
python app.py

Future Improvements

Automatic AJ code generation

Reorder-level alerts

Inventory summary by size or code

CSV import and export

Desktop application packaging

License

This project is intended for personal and internal business use.