// AEGIS — Python FastAPI Backend Bridge
// Manages lifecycle of the Python sidecar process

const { app } = require('electron');
const path = require('path');
const { spawn } = require('child_process');
const net = require('net');

class PythonBridge {
  constructor(dataDir, authToken) {
    this.dataDir = dataDir;
    this.authToken = authToken;
    this.process = null;
    this.port = null;
    this.healthCheckInterval = null;
    this.consecutiveFailures = 0;
    this._running = false;
  }

  getSidecarPath() {
    const platform = process.platform;
    const exe = platform === 'win32' ? 'aegis_server.exe' : 'aegis_server';
    if (app.isPackaged) {
      return path.join(process.resourcesPath, 'python-sidecar', exe);
    }
    return null; // Development: use system Python
  }

  async findAvailablePort() {
    return new Promise((resolve, reject) => {
      const server = net.createServer();
      server.listen(0, '127.0.0.1', () => {
        const port = server.address().port;
        server.close(() => resolve(port));
      });
      server.on('error', reject);
    });
  }

  async start() {
    this.port = await this.findAvailablePort();
    const sidecarPath = this.getSidecarPath();

    const args = [
      '--port', String(this.port),
      '--data-dir', this.dataDir,
      '--auth-token', this.authToken,
    ];

    if (sidecarPath) {
      // Production: run compiled sidecar
      this.process = spawn(sidecarPath, args, {
        stdio: ['ignore', 'pipe', 'pipe'],
        windowsHide: true,
      });
    } else {
      // Development: run from source
      const pythonDir = path.join(__dirname, '..', '..', 'python');
      this.process = spawn('python3', ['-m', 'aegis_server', ...args], {
        stdio: ['ignore', 'pipe', 'pipe'],
        cwd: pythonDir,
        env: { ...process.env, PYTHONUNBUFFERED: '1' },
        windowsHide: true,
      });
    }

    this.process.stdout.on('data', (data) => {
      console.log(`[Python] ${data.toString().trim()}`);
    });

    this.process.stderr.on('data', (data) => {
      console.error(`[Python] ${data.toString().trim()}`);
    });

    this.process.on('exit', (code) => {
      console.log(`[Python] Server exited with code ${code}`);
      this._running = false;
    });

    // Wait for server to be ready
    await this.waitForReady();
    this._running = true;

    // Start health monitoring
    this.startHealthCheck();

    return this.port;
  }

  async waitForReady(timeoutMs = 30000) {
    const start = Date.now();
    while (Date.now() - start < timeoutMs) {
      try {
        const res = await fetch(`http://127.0.0.1:${this.port}/health`, {
          headers: { 'Authorization': `Bearer ${this.authToken}` },
        });
        if (res.ok) return;
      } catch {}
      await new Promise(r => setTimeout(r, 500));
    }
    throw new Error('Python server failed to start within timeout');
  }

  startHealthCheck() {
    this.healthCheckInterval = setInterval(async () => {
      try {
        const res = await fetch(`http://127.0.0.1:${this.port}/health`, {
          headers: { 'Authorization': `Bearer ${this.authToken}` },
          signal: AbortSignal.timeout(3000),
        });
        if (res.ok) {
          this.consecutiveFailures = 0;
        } else {
          this.consecutiveFailures++;
        }
      } catch {
        this.consecutiveFailures++;
      }

      if (this.consecutiveFailures >= 3) {
        console.error('[Python] Server unresponsive. Restarting...');
        this.killProcess();
        try {
          await this.start();
        } catch (err) {
          console.error(`[Python] Restart failed: ${err.message}`);
        }
      }
    }, 5000);
  }

  isRunning() {
    return this._running && this.process && !this.process.killed;
  }

  killProcess() {
    if (this.process) {
      this.process.kill('SIGTERM');
      setTimeout(() => {
        if (this.process && !this.process.killed) {
          this.process.kill('SIGKILL');
        }
      }, 5000);
      this.process = null;
      this._running = false;
    }
  }

  kill() {
    if (this.healthCheckInterval) {
      clearInterval(this.healthCheckInterval);
      this.healthCheckInterval = null;
    }
    this.killProcess();
  }
}

module.exports = { PythonBridge };
