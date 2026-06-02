# YouTube Channel Browser

Fetch all videos from any YouTube channel and sort them by duration, views, title, or publish date. Supports `@handles`, channel URLs, and channel IDs.

## Prerequisites

- Python 3.8+
- A [YouTube Data API v3 key](https://console.cloud.google.com/) (free — 10,000 units/day)

## Setup

**1. Clone the repo**

```bash
git clone https://github.com/cyrts/youtube-fetcher
cd youtube-fetcher
```

**2. Create and activate a virtual environment**

Linux / macOS:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows — PowerShell:
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

> If you get a "running scripts is disabled" error, run this once first:
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```

Windows — Command Prompt:
```cmd
python -m venv .venv
.venv\Scripts\activate
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

**4. Add your API key**

```bash
cp .env.example .env   # Windows: copy .env.example .env
```

Open `.env` and replace `your_api_key_here` with your YouTube Data API v3 key.

**5. Run the app**

```bash
uvicorn main:app --reload
```

Open [http://localhost:8000](http://localhost:8000) in your browser.

## Getting a YouTube API Key

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a project (or select an existing one)
3. Go to **APIs & Services → Library** and enable **YouTube Data API v3**
4. Go to **APIs & Services → Credentials**, click **Create Credentials → API key**
5. Copy the key into your `.env` file

## Usage

Enter any of the following into the search box:

- `@mkbhd`
- `https://www.youtube.com/@veritasium`
- `UCxxxxxxxxxxxxxxxxxxxxxx` (channel ID)

Click a column header to sort. Use **Exclude Shorts** to hide videos under 60 seconds.
