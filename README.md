# Python Advanced Examination Portal

Flask application with candidate registration, a 180-minute exam, 30 MCQs, 20 coding prompts, result storage, and an admin dashboard.

## Important grading note

MCQ scoring is fully automatic. Coding submissions are sent to an external Judge0 service; candidate code is not run inside the Flask/Render web process. Configure a Judge0-compatible API key and endpoint before opening the portal publicly. The project includes server-side hidden test harnesses for all 20 coding questions (31–50). Each coding answer is submitted to Judge0 for isolated execution against its question-specific tests. A question receives 8 marks only when its full hidden test harness passes; otherwise it receives 0. Test the grader configuration and representative submissions before opening the exam publicly. This all-or-nothing scoring is suitable for practice assessments; consider adding partial-credit test scoring and manual review before using results for hiring, certification, or other high-stakes decisions.

## Run locally

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
set SECRET_KEY=replace-me
set ADMIN_PASSWORD=replace-me
python app.py
```

Open http://127.0.0.1:5000. Admin: http://127.0.0.1:5000/admin/login.

## Deploy to Render

1. Create a GitHub repository and push this folder to it.
2. In Render, choose **New + → Blueprint** and connect the repository. Render reads `render.yaml`.
3. Set `ADMIN_PASSWORD` to a long unique password. Set `ADMIN_USERNAME` if desired.
4. Set `JUDGE0_API_KEY` to your Judge0/RapidAPI key. Confirm your account permits submissions and the selected endpoint supports Python 3 (Judge0 language ID 71).
5. Deploy. Render provides a public `https://...onrender.com` URL. Share that URL with candidates.
6. Test registration, timer, submission, results, and grading with test accounts before distributing it.

## Security and production checklist

- Use a strong `SECRET_KEY` and admin password; never commit credentials.
- Keep the Render persistent disk enabled for SQLite persistence. A paid Render web service may be required for persistent disks; verify current Render plan/pricing before deployment.
- Judge0 is an external code execution dependency. Review its terms, privacy, rate limits, retention, and security posture before sending candidate code.
- Add rate limiting, CSRF protection, email verification, data retention/deletion policy, and stronger admin access controls before a high-traffic public launch.
- Do not remove Judge0 CPU/memory/time limits. Do not execute candidate code directly in the Flask process.
- The sample grading harness for coding questions 32–50 must be completed before relying on those coding scores.


