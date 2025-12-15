# GitHub Repository Setup Instructions

## Quick Setup (5 minutes)

### Step 1: Create Repository on GitHub

1. Go to [https://github.com/new](https://github.com/new)
2. Fill in the details:
   - **Repository name**: `ahead-foundations` (or your preferred name)
   - **Description**: `Foundation research and prioritization tool for UCL GBSH's AHEAD Centre`
   - **Visibility**: Choose **Private** (recommended) or Public
   - **DO NOT** initialize with README, .gitignore, or license (we already have these)
3. Click **"Create repository"**

### Step 2: Connect Local Repository to GitHub

After creating the repository, GitHub will show you commands. Use these:

```bash
# Add the remote repository
git remote add origin https://github.com/YOUR-USERNAME/ahead-foundations.git

# Verify the remote was added
git remote -v

# Push your code to GitHub
git branch -M main
git push -u origin main
```

**Replace `YOUR-USERNAME`** with your actual GitHub username.

### Step 3: Verify Upload

1. Refresh your GitHub repository page
2. You should see all 24 files committed
3. Verify the README.md displays correctly

---

## Current Repository Status

✅ **Local Git Repository**: Initialized
✅ **Initial Commit**: Created (24 files, 3370 lines)
✅ **Files Tracked**: All source code, tests, configuration
✅ **.gitignore**: Properly configured to exclude secrets

### What's Included

**Core Application** (1,826 lines):
- `main.py` - CLI entry point
- `config.py` - Configuration management
- `src/api_client.py` - Perplexity API client
- `src/openai_client.py` - OpenAI API client
- `src/foundation_processor.py` - Research phase processor
- `src/scoring_processor.py` - Scoring phase processor
- `src/prompt_manager.py` - Prompt template management
- `src/utils.py` - Utility functions (security hardened)
- `src/exceptions.py` - Custom exception hierarchy

**Test Suite** (271 lines):
- `tests/unit/test_utils.py` - 29 comprehensive tests
- Security tests for directory traversal prevention
- Functionality and edge case coverage

**Configuration**:
- `requirements.txt` - Production dependencies
- `requirements-dev.txt` - Development tools
- `.env.example` - Environment variable template
- `prompts/` - Research and scoring prompt templates

**Documentation**:
- `README.md` - Comprehensive project documentation
- `.gitignore` - Git ignore rules

---

## Repository Settings (Recommended)

After pushing to GitHub, configure these settings:

### 1. Branch Protection

Go to **Settings > Branches > Add rule**:
- Branch name pattern: `main`
- ✅ Require pull request reviews before merging
- ✅ Require status checks to pass before merging
- ✅ Require conversation resolution before merging

### 2. Secrets Management

Go to **Settings > Secrets and variables > Actions**:

Add these secrets for CI/CD (if you set up GitHub Actions):
- `PERPLEXITY_API_KEY`
- `OPENAI_API_KEY`

**⚠️ IMPORTANT**: Never commit your actual `.env` file!

### 3. Security Alerts

Go to **Settings > Code security and analysis**:
- ✅ Enable Dependabot alerts
- ✅ Enable Dependabot security updates
- ✅ Enable Secret scanning

---

## Collaborator Access

To add team members:

1. Go to **Settings > Collaborators**
2. Click **Add people**
3. Enter GitHub usernames
4. Set permission level:
   - **Admin**: Full access
   - **Write**: Can push code
   - **Read**: View-only access

---

## Next Steps After GitHub Setup

### 1. Update Repository URL in Documentation

If you named your repository differently, update links in:
- README.md
- Any other documentation

### 2. Set Up GitHub Actions (Optional)

Create `.github/workflows/ci.yml` for automated testing:

```yaml
name: CI

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install -r requirements.txt -r requirements-dev.txt
      - run: pytest tests/ -v
      - run: ruff check src/
      - run: mypy src/
```

### 3. Create GitHub Issues for Refactoring Tasks

Based on `.claude/refactoring.md`, create issues for:
- HP-3: Complete unit test suite
- HP-4: Add Pydantic models
- HP-5: Finish exception hierarchy (OpenAI client, prompt manager)
- HP-6: Extract checkpoint manager

### 4. Set Up Project Board (Optional)

Create a **Project Board** to track refactoring progress:
1. Go to **Projects** tab
2. Create new project
3. Add columns: To Do, In Progress, Done
4. Link issues from refactoring.md

---

## Troubleshooting

### Issue: "Repository not found" or "Permission denied"

**Solution**: Check you're using the correct remote URL

```bash
git remote -v
# Should show: origin  https://github.com/YOUR-USERNAME/ahead-foundations.git

# If wrong, update it:
git remote set-url origin https://github.com/YOUR-USERNAME/ahead-foundations.git
```

### Issue: "Authentication failed"

**Solution**: You may need to use a Personal Access Token instead of password

1. Go to GitHub **Settings > Developer settings > Personal access tokens > Tokens (classic)**
2. Generate new token with `repo` scope
3. Use the token as your password when pushing

**Or use SSH instead**:
```bash
git remote set-url origin git@github.com:YOUR-USERNAME/ahead-foundations.git
```

### Issue: "Failed to push - large files"

**Solution**: Check if you accidentally committed output files

```bash
# See what would be pushed
git ls-files --cached | head -20

# If you see output files, they should be in .gitignore
# Remove them from git (keeps local files):
git rm --cached output/**/*.md
git commit -m "Remove output files from tracking"
```

---

## Security Checklist

Before pushing, verify:

- ✅ No `.env` file in repository (check: `git ls-files | grep .env`)
- ✅ No API keys in code (check: `git grep -i "api_key.*=" | grep -v "os.getenv"`)
- ✅ `.gitignore` properly configured
- ✅ `input/foundations.csv` not committed (may contain sensitive data)
- ✅ `output/` directory empty (only `.gitkeep` tracked)
- ✅ `logs/` directory empty (only `.gitkeep` tracked)

---

## Repository Visibility

### Private Repository (Recommended)

**Advantages**:
- ✅ API keys safer if accidentally committed
- ✅ Foundation data remains confidential
- ✅ UCL/AHEAD internal tool
- ✅ Control over who sees refactoring progress

**Disadvantages**:
- Collaborators need explicit access
- Can't showcase on public profile

### Public Repository

**Advantages**:
- ✅ Can showcase your work
- ✅ Easy collaboration
- ✅ GitHub Actions free minutes

**Disadvantages**:
- ⚠️ Must be extremely careful with secrets
- ⚠️ Foundation data must be anonymized
- ⚠️ Code visible to everyone

**Recommendation**: Start with **Private**, can make Public later after sanitizing any sensitive data.

---

## Questions?

If you encounter any issues:
1. Check the troubleshooting section above
2. Review GitHub's official documentation: https://docs.github.com/en/get-started
3. Check git status: `git status`
4. Check remote configuration: `git remote -v`

---

**Created**: 2025-12-14
**Repository**: ahead-foundations
**Initial Commit**: ae5efc5
**Files**: 24 files, 3,370 lines of code
