@echo off
REM Script to start the Senior Executive Assistant Agent watcher loop

echo Starting Senior Executive Assistant Agent - The Watcher Loop...
echo Monitoring Needs_Action folder for high priority files every 2 minutes...

cd /d "C:\Users\Home\hello\zerohakathon"

python watcher_loop.py

pause