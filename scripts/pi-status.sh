#!/usr/bin/env bash
set -u

printf '== identity ==\n'
hostname
uptime

printf '\n== memory and swap ==\n'
free -h
swapon --show || true

printf '\n== storage ==\n'
df -h /

printf '\n== top resident processes ==\n'
ps -eo pid,ppid,user,stat,rss,vsz,comm,args --sort=-rss | head -15

printf '\n== WinkMan processes ==\n'
pgrep -af 'python.*main.py' || true

printf '\n== network ==\n'
ip -br addr

printf '\n== recent warnings ==\n'
journalctl -b -p warning..alert --no-pager | tail -40 || true
