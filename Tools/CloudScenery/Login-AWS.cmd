@echo off
echo Sign in to AWS in the browser. Keep passwords and MFA codes out of chat.
"%~dp0..\AWSCLI\Amazon\AWSCLIV2\aws.exe" login --profile flightline --region us-east-1
if errorlevel 1 pause
