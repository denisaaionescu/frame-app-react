# eInkFrame

A self-hosted e-ink photo frame running on a Raspberry Pi 3B. Manage photo galleries and display settings through a web UI accessible on your local network.

- **Display:** Waveshare GDEP073E01 Spectra E6 — 800×480, 7-colour e-ink
- **Backend:** FastAPI (Python) serving a prebuilt React SPA
- **Frontend:** React + TypeScript + Vite + Tailwind CSS

---

## Development (laptop / WSL)

No Raspberry Pi or e-ink display required — the backend automatically uses a no-op mock driver when `RUNNING_ON_PI` is not set.

### Prerequisites

- Python 3.11+
- Node.js 18+

### 1. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
fastapi dev main.py
```

API is available at `http://localhost:8000`. Interactive docs at `http://localhost:8000/docs`.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend is available at `http://localhost:5173`. API calls are proxied to `http://localhost:8000` automatically via the Vite dev proxy.

### Accessing from another device on the same network (WSL only)

WSL2 does not expose ports to your local network by default.

**Recommended:** Use mirrored networking. Add this to `%USERPROFILE%\.wslconfig` on Windows:

```ini
[wsl2]
networkingMode=mirrored
```

Then run `wsl --shutdown` and reopen your terminal. You'll also need a firewall rule:

```powershell
# Run in Windows PowerShell as Administrator
netsh advfirewall firewall add rule name="WSL Dev" dir=in action=allow protocol=TCP localport=8000
```

Then access via your Windows machine's local IP (e.g. `http://192.168.1.x:8000`).

---

## Production Deployment (Raspberry Pi 3B)

### 1. Ubuntu setup

Enable SPI by editing the Pi's boot config, then add your user to the required groups. Without this, the SPI driver will fail without root.

**Enable SPI:**
```bash
sudo nano /boot/firmware/config.txt
# Add this line:
dtparam=spi=on
```

Then reboot:
```bash
sudo reboot
```

**Add user to GPIO/SPI groups:**
```bash
sudo usermod -aG gpio,spi $USER
# Log out and back in for group membership to take effect
```

Verify SPI is active:
```bash
ls /dev/spidev*   # Should show /dev/spidev0.0
```

**Fix GPIO memory device permissions:**
```bash
echo 'SUBSYSTEM=="bcm2835-gpiomem", KERNEL=="gpiomem", GROUP="gpio", MODE="0660"' | sudo tee /etc/udev/rules.d/99-gpiomem.rules
sudo udevadm control --reload-rules && sudo udevadm trigger
```

Verify permissions:
```bash
ls -l /dev/gpiomem   # Should show: crw-rw---- root gpio
```

### 2. Build the frontend

On your development machine:

```bash
cd frontend
npm install
npm run build
# Outputs to backend/frontend_build/
```

### 3. Clone the project on the Pi

SSH into the Pi and clone the repo:

```bash
ssh raoul@rpi.local
git clone https://github.com/your-username/eInkFrame.git ~/eInkFrame
```

### 4. Set up the Python environment on the Pi

```bash
cd ~/eInkFrame
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
```

### 5. Create the systemd service

Create `/etc/systemd/system/einkframe.service`:

```ini
[Unit]
Description=eInk Frame
After=network.target

[Service]
User=raoul
WorkingDirectory=/home/raoul/eInkFrame/backend
Environment=RUNNING_ON_PI=true
ExecStartPre=+/bin/bash -c 'chown root:gpio /dev/gpiomem; chmod g+rw /dev/gpiomem'
ExecStart=/home/raoul/eInkFrame/backend/.venv/bin/python -m uvicorn main:app --host 0.0.0.0 --port 8000
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Enable and start it:

```bash
sudo systemctl daemon-reload
sudo systemctl enable einkframe
sudo systemctl start einkframe
```

### 6. Verify

```bash
sudo systemctl status einkframe
journalctl -u einkframe -f   # Live logs
```

The app will be available at `http://rpi.local:8000` from any device on your local network.

---

## Updating

After pushing changes to the repo:

```bash
# 1. Rebuild the frontend (on your dev machine) and commit the build output
cd frontend && npm run build
git add ../backend/frontend_build && git commit -m "rebuild frontend" && git push

# 2. Pull on the Pi and restart
ssh raoul@rpi.local 'cd ~/eInkFrame && git pull && sudo systemctl restart einkframe'
```

---

## Configuration

Settings are persisted in `backend/data/settings.json` and managed through the UI. Key settings:

| Setting | Description |
|---|---|
| `displayed_gallery` | Gallery currently shown on the frame |
| `displayed_style` | `original` or `frame` (dithered for e-ink) |
| `displayed_image` | Current image filename (or `img_-1` for sequential) |
| `timer_seconds` | Seconds between image changes (minimum 10) |
| `display_continuous_image` | If true, holds a single image indefinitely |

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `RUNNING_ON_PI` | `false` | Set to `true` on the Pi to use the real SPI driver |
| `DATA_DIR` | `backend/data` | Path (relative to project root) for photos and JSON storage |

---

## Troubleshooting

### Service fails after reboot with GPIO permission errors

If the service fails to start after reboot with errors like `RuntimeError: No access to /dev/mem`, follow these steps:

1. Check `/dev/gpiomem` permissions:
```bash
ls -l /dev/gpiomem
```

Expected: `crw-rw---- 1 root gpio`. If showing `crw------- 1 root root`, permissions are wrong.

2. Verify the udev rule was created:
```bash
cat /etc/udev/rules.d/99-gpiomem.rules
```

Should contain: `SUBSYSTEM=="bcm2835-gpiomem", KERNEL=="gpiomem", GROUP="gpio", MODE="0660"`

3. Reload and trigger udev rules:
```bash
sudo udevadm control --reload-rules
sudo udevadm trigger
ls -l /dev/gpiomem   # Verify it now shows root:gpio ownership
```

4. Restart the service:
```bash
sudo systemctl restart einkframe
```

### Service fails with `status=217/USER`

The user configured in the service file (User=raoul) does not exist. Check:
```bash
id raoul
```

If the user doesn't exist or the username in the service is wrong, update `/etc/systemd/system/einkframe.service` with the correct username and run:
```bash
sudo systemctl daemon-reload
sudo systemctl restart einkframe
```

### Service fails with `status=203/EXEC`

The ExecStart command path is wrong or the executable doesn't exist. Verify:
```bash
ls -l /home/raoul/eInkFrame/backend/.venv/bin/python
ls -l /home/raoul/eInkFrame/backend/.venv/bin/uvicorn
```

Update the path in `/etc/systemd/system/einkframe.service` if needed, then:
```bash
sudo systemctl daemon-reload
sudo systemctl restart einkframe
```

### Debugging commands

Live logs:
```bash
journalctl -u einkframe -f
```

Last 50 log lines:
```bash
journalctl -u einkframe -n 50 --no-pager
```

Service details:
```bash
systemctl status einkframe
sys systemctl cat einkframe
```

Check if the app is listening:
```bash
ss -ltnp | grep 8000
curl -I http://127.0.0.1:8000
```

Permissions sanity check:
```bash
groups
ls -l /dev/gpiomem
ls /dev/spidev*
```