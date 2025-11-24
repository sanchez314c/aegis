// AEGIS — Ollama AI Service
// Vision classification, text queries, embeddings, report generation

const { Ollama } = require('ollama');

class OllamaService {
  constructor() {
    this.client = new Ollama({ host: 'http://localhost:11434' });
    this.connected = false;
    this.availableModels = [];
  }

  async checkConnection() {
    try {
      const response = await fetch('http://localhost:11434/api/version', {
        signal: AbortSignal.timeout(3000),
      });
      if (response.ok) {
        this.connected = true;
        await this.refreshModels();
        return { connected: true, version: (await response.json()).version };
      }
    } catch (err) {
      this.connected = false;
      return { connected: false, error: err.message };
    }
  }

  async refreshModels() {
    try {
      const list = await this.client.list();
      this.availableModels = list.models.map(m => ({
        name: m.name,
        size: m.size,
        family: m.details?.family,
        parameterSize: m.details?.parameter_size,
        quantization: m.details?.quantization_level,
        isVision: m.details?.families?.includes('clip') ||
                  m.details?.families?.includes('qwen3vl') ||
                  m.name.includes('-vl'),
        isEmbedding: m.name.includes('embed') || m.name.includes('nomic'),
      }));
      return this.availableModels;
    } catch {
      return [];
    }
  }

  async chat(model, messages, options = {}) {
    if (!this.connected) throw new Error('Ollama not connected');
    const response = await this.client.chat({
      model,
      messages,
      stream: false,
      options: {
        temperature: options.temperature ?? 0.3,
        num_ctx: options.contextLength ?? 4096,
        ...options,
      },
    });
    return response;
  }

  async *chatStream(model, messages, options = {}) {
    if (!this.connected) throw new Error('Ollama not connected');
    const response = await this.client.chat({
      model,
      messages,
      stream: true,
      options: {
        temperature: options.temperature ?? 0.3,
        num_ctx: options.contextLength ?? 4096,
        ...options,
      },
    });
    for await (const part of response) {
      yield part.message.content;
    }
  }

  async analyzeImage(model, imagePath, prompt) {
    if (!this.connected) throw new Error('Ollama not connected');
    const fs = require('fs');
    const imageBuffer = fs.readFileSync(imagePath);
    const base64Image = imageBuffer.toString('base64');

    const response = await this.client.chat({
      model: model || 'qwen3-vl:8b',
      messages: [{
        role: 'user',
        content: prompt || 'Describe what you see in this image in detail. Focus on any aerial phenomena, unusual objects, or anomalous features.',
        images: [base64Image],
      }],
      stream: false,
      options: { temperature: 0.2, num_ctx: 8192 },
    });
    return response.message.content;
  }

  async embed(text, model = 'nomic-embed-text') {
    if (!this.connected) throw new Error('Ollama not connected');
    const response = await this.client.embed({
      model,
      input: Array.isArray(text) ? text : [text],
    });
    return response.embeddings;
  }

  async chatJSON(model, messages, schema = null) {
    if (!this.connected) throw new Error('Ollama not connected');
    const response = await this.client.chat({
      model,
      messages,
      format: schema || 'json',
      stream: false,
      options: { temperature: 0.1 },
    });
    try {
      return JSON.parse(response.message.content);
    } catch {
      return { raw: response.message.content, parseError: true };
    }
  }
}

module.exports = { OllamaService };
