@echo off
rem Double-click to publish the landing site to cardwave.cc:
rem  1. fetches GitHub's main; the daily job (roleplay-models.yml) commits there, so newer commits are normal: they are
rem     listed and taken only after a yes (your work rebased on top of them), else nothing changes;
rem  2. builds the site (python build.py), so the language pages, stamped pages and sitemap match the edits; after an
rem     edit of the card writing guide, run cardwave-next's `python tools/card_guide.py landing <this folder>` first,
rem     which writes src\card-writing-guide.html, the page's text;
rem  3. commits every change (new files only after a yes: the whole folder is public) and pushes main, after which
rem     GitHub Pages deploys it. A push refused because the daily job committed meanwhile starts over, at most 3 times.
setlocal
cd /d "%~dp0"
set PUSHLOG=%TEMP%\cardwave-publish-push.txt
set TRIES=0

for /f %%b in ('git branch --show-current') do set BRANCH=%%b
if not "%BRANCH%"=="main" (
  echo Publish from the main branch only.
  goto end
)

:again
set /a TRIES+=1
git fetch --quiet origin main || goto failed
for /f %%c in ('git rev-list --count HEAD..origin/main') do set NEWER=%%c
if "%NEWER%"=="0" goto build
echo GitHub has %NEWER% newer commit(s):
git log --oneline HEAD..origin/main
choice /m "Take them and publish on top of them"
if errorlevel 2 goto nothing
rem sitemap.xml is written whole by the build: a local change is dropped here and rewritten below
git checkout -- sitemap.xml
git rebase --autostash origin/main
if errorlevel 1 (
  git rebase --abort 2>nul
  echo Your changes and GitHub's newer commits touch the same lines; nothing was published.
  goto end
)

:build
rem Unsettled clash markers (from a rebase that could not put your edits back) are never published
for /f %%f in ('git ls-files -u') do goto clash
git grep -q -e "^<<<<<<< " -e "^>>>>>>> " && goto clash
python build.py || goto failed

set NEWFILES=
for /f "delims=" %%f in ('git ls-files --others --exclude-standard') do set NEWFILES=1
if not defined NEWFILES goto commit
echo New files, which would be public on cardwave.cc:
git ls-files --others --exclude-standard
choice /m "Publish them too"
if errorlevel 2 (
  echo Nothing was published; move or delete those files, or answer yes.
  goto end
)

:commit
git add --all || goto failed
git diff --cached --quiet
if errorlevel 1 (
  git diff --cached --name-only
  git commit --quiet -m "Landing pages updated" || goto failed
)
for /f %%c in ('git rev-list --count origin/main..HEAD') do set AHEAD=%%c
if "%AHEAD%"=="0" (
  echo Nothing to publish: GitHub already has everything.
  goto end
)
git push --quiet origin main 2>"%PUSHLOG%"
if not errorlevel 1 (
  echo Published. GitHub Pages now deploys it to cardwave.cc.
  goto end
)
findstr /c:"rejected" "%PUSHLOG%" >nul || (
  type "%PUSHLOG%"
  goto failed
)
if %TRIES% geq 3 (
  echo GitHub kept getting newer commits; nothing more was pushed. Run it again.
  goto end
)
echo GitHub got a newer commit meanwhile; trying again.
goto again

:clash
echo Your edits clash with GitHub's newer commits; nothing was published. The files marked ^<^<^<^<^<^<^< need a
echo choice; then git add them, run "git stash drop" if git kept your edits in its stash, and run this again.
goto end

:nothing
echo Nothing was published.
goto end

:failed
echo That step failed (see above); nothing more was done.

:end
if exist "%PUSHLOG%" del "%PUSHLOG%"
pause
