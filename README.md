# KnowledgeOps Copilot

A local-first desktop app for searching company documents and answering questions with source-backed snippets.

This version is intentionally focused on the program only. Blog, GitHub Pages, and LinkedIn materials can be added later after the app works correctly.

## What this app does

- Runs locally on your computer.
- Opens a simple desktop GUI with a light/dark mode toggle.
- Indexes local folders containing documents.
- Supports `.txt`, `.md`, `.csv`, `.json`, `.py`, `.pdf`, and `.docx` files.
- Answers questions using keyword scoring and source snippets.
- Shows confidence, file names, modified dates, and freshness warnings.
- Logs searches to `output/query_log.csv`.
- Can be packaged into a Windows `.exe` with PyInstaller.

## Recommended folder location

Unzip this folder to your Desktop so the path looks like this:

```powershell
C:\Users\"youruser"\Desktop\KnowledgeOps-Copilot
```

Then open PowerShell and run:

```powershell
cd "$env:USERPROFILE\Desktop\KnowledgeOps-Copilot"
```

## Step 1 - Create the virtual environment and install modules

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\1_setup_venv.ps1
```

This creates:

```text
.venv\
```

And installs the modules listed in `requirements.txt`.

## Step 2 - Run the app from Python

```powershell
.\2_run_app.ps1
```

In the app, click **Browse**, select the `sample_docs` folder, then click **Build / Refresh Index**.

Try this question:

```text
What is the password reset process?
```

## Step 3 - Build the EXE

```powershell
.\3_build_exe.ps1
```

The finished EXE should appear here:

```text
dist\KnowledgeOpsCopilot.exe
```

Run it with:

```powershell
& ".\dist\KnowledgeOpsCopilot.exe"
```

## Step 4 - Optional tests

```powershell
.\4_run_tests.ps1
```
