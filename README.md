#  SnapQuery

Ask your database anything, in plain English. SnapQuery is a beautiful, lightweight, and AI-powered natural-language-to-SQL exploration tool that translates conversational questions into precise SQL queries, executes them, and displays interactive results instantly.



##  Features

-  **Multi-Source Connections:** Connect seamlessly to live **MySQL**, **PostgreSQL**, or **SQLite** databases, or simply upload a **CSV file** (up to 200 MB).
-  **Intelligent Schema Introspection:** Instantly reads database schemas, tables, columns, and data types, rendering them in an interactive sidebar tree.
-  **Gemini-Powered Engine:** Translates complex natural language prompts into optimized SQL tailored specifically to your active schema using Google Gemini.
- **SQL Code Preview:** Displays generated SQL code for full transparency and verification before/during execution.
- **Interactive Results Table:** View returned rows instantly in a high-performance grid, complete with type highlighting (e.g., numeric alignment) and row count statistics.
-  **Session Query History:** Keep track of previously run prompts during your session and re-run them with a single click.
-  **Developer-First UX:** Premium dark-mode design using modern typography (*Space Grotesk* and *JetBrains Mono*), ambient glows, smooth micro-animations, and full keyboard shortcut support (`Cmd/Ctrl + Enter` to execute queries).

---

##  Tech Stack

### Frontend
- **HTML5 & CSS3:** Semantic elements, vanilla CSS custom properties (variables), modern typography, and glassmorphic micro-animations.
- **JavaScript (Vanilla ES6+):** Responsive SPA architecture, drag-and-drop CSV handling, and fully asynchronous REST integration.

### Backend
- **Python (FastAPI):** High-performance, async API framework.
- **SQLAlchemy:** Dialect-agnostic connection handling and deep database schema introspection.
- **Google Gemini API:** LLM integration for intelligent prompt-to-SQL mapping.

---

##  Getting Started

Follow these steps to set up and run SnapQuery locally on your machine.

### Prerequisites
- Python 3.8 or higher installed.
- A Google Gemini API Key. You can get one from the [Google AI Studio](https://aistudio.google.com/).

---

### 1. Set Up the Backend

1. Navigate to the `backend` directory:
   ```bash
   cd backend
   ```

2. Create a virtual environment and activate it:
   * **On macOS/Linux:**
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```
   * **On Windows:**
     ```bash
     python -m venv .venv
     .venv\Scripts\activate
     ```

3. Install the dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Create a `.env` file in the `backend/` folder and add your Gemini API Key:
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   ```

5. Start the FastAPI development server:
   ```bash
   uvicorn app.main:app --reload
   ```
   The backend API will run at `http://127.0.0.1:8000`.

---

### 2. Run the Frontend

The frontend is a lightweight, zero-build single page application.

- **Option A (Simple):** Simply double-click the `index.html` file in your file explorer to open it directly in any web browser.
- **Option B (Recommended):** Use a local static server to serve it (e.g., VS Code's *Live Server* extension, or Python's built-in HTTP server from the root directory):
  ```bash
  python3 -m http.server 3000
  ```
  Then open `http://localhost:3000` in your browser.

*Note: The frontend is configured to automatically route API requests to `http://127.0.0.1:8000` when running locally.*

---

##  How It Works

1. **Connect:** When you enter database credentials or upload a CSV file, FastAPI initializes a local connection session.
2. **Introspect:** SQLAlchemy inspects the database to retrieve all tables and their columns/types.
3. **Query:** You enter a conversational prompt (e.g., *"Find the top 5 highest-priced items in category 'Electronics'"*).
4. **Translate:** FastAPI packs the question and your specific schema context into a structured prompt and sends it to the Gemini model.
5. **Execute:** Gemini returns the raw SQL query. The backend runs it safely against your connection and returns the rows to the UI.

---

## Security Note
SnapQuery is built for local data exploration. It is recommended to use read-only database users/roles when connecting to production databases to guarantee data safety.

---

##  License
This project is open-source. Feel free to customize and build upon it!
