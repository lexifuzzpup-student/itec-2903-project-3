# itec-2903-lecture-9

# Plant Store LLM Chatbot
This is a chatbot for a Plant Store using Google Gemini that can search for:
    - Store Order Status for Customers
    - General store policies on returns, refunds, etc.
    - Level of care needed for each unique plant in store
    - Searching for specific plants by size

## Setup
Create your `.env`:
```sh
cp .env.example .env
```
Fill in its information with your own keys and configuration.

### Install dependencies:
```sh
pip install -r requirements.txt
```

### Download additional RAG files and generate RAG embeddings:
```sh
./setup.sh
```

## Running
To start a chat with the agent, run `main.py`:
```sh
python3 main.py
```