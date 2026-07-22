.PHONY: start stop

start:
	powershell -ExecutionPolicy Bypass -File .\scripts\dev.ps1 -Action start

stop:
	powershell -ExecutionPolicy Bypass -File .\scripts\dev.ps1 -Action stop
