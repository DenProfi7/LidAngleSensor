# Publishing the project to GitHub

Follow these steps to upload the existing project to a new GitHub repository:

1. Sign in to GitHub and create a **new repository** (without adding README, license, or .gitignore).
2. In the project root, initialize git if needed:
   ```bash
   git init
   ```
3. Add the remote pointing to your new repository:
   ```bash
   git remote add origin https://github.com/<your-username>/<repo-name>.git
   ```
4. Add all files and commit:
   ```bash
   git add .
   git commit -m "Initial commit"
   ```
5. Push the main branch to GitHub:
   ```bash
   git branch -M main
   git push -u origin main
   ```
6. Share the repository URL when you want others to access the code.

If a repository is already initialized with a different remote, update it with:
```bash
git remote set-url origin https://github.com/<your-username>/<repo-name>.git
```
