# Independent Environment Instructions (OPTIONAL)
The following steps set up an independent environment for Claude Code to run in so as
to ensure the agent does not escape the active, working directory. If deciding to
implement the plan without setting up an independent environment, just remove the
isolated-claude-settings.json file.

NOTE: Implementing an independent environment is completely optional and is not necessary to run the plan.

NOTE: After implementing, Claude should act like it has never been activated before
(the link to log back in should show up and then, after logging in, Claude will ask
what theme you want and if you trust the directory you are in)

NOTE: `isolated-claude-settings.json` is set up to work on the original Windows OS device these simulations were run on [20-intel i7-CPU workstation with GeForce RTX 4060 GPU, Windows OS (Windows 11 Home)]. It is possible slight changes to this file may need to be made due to Windows OS updates and differences between devices. 

---
### Step 1
Open Windows PowerShell

### Step 2 
Navigate to folder/directory where the independent run will take place

### Step 3
Set up independent Claude environment directory:
```powershell
$env:CLAUDE_CONFIG_DIR="$HOME\.claude-<run_folder_name>"
```
Replace `<run_folder_name>` with desired environment name

### Step 4
Disable auto memory:
```powershell
$env:CLAUDE_CODE_DISABLE_AUTO_MEMORY="1"
```
### Step 5
Start Claude Code up with .json environment settings in the folder:
```powershell
claude --settings ".\isolated-claude-settings.json"
```