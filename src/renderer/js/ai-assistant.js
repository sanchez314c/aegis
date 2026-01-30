// ═══════════════════════════════════════════════════════════
//  AEGIS AI ASSISTANT — Ollama Chat & Analysis Interface
// ═══════════════════════════════════════════════════════════

class AIAssistant {
  constructor() {
    this.models = { vision: null, text: null, embedding: null, report: null };
    this.chatHistory = [];
    this.isStreaming = false;
    this._streamHandle = null;
  }

  async init() {
    try {
      const status = await window.aegis.ai.check();
      if (!status?.connected) {
        console.warn('[AI] Ollama not connected');
        return;
      }

      const models = await window.aegis.ai.listModels();
      if (models?.length) {
        console.log(`[AI] ${models.length} models available`);
      }

      // Load configured model names from settings
      const visionModel = await window.aegis.settings.get('vision_model');
      const textModel = await window.aegis.settings.get('text_model');
      const embeddingModel = await window.aegis.settings.get('embedding_model');
      const reportModel = await window.aegis.settings.get('report_model');

      this.models.vision = visionModel || 'qwen3-vl:8b';
      this.models.text = textModel || 'qwen3-nothink:8b';
      this.models.embedding = embeddingModel || 'nomic-embed-text';
      this.models.report = reportModel || 'qwen3:30b-nothink';

    } catch (e) {
      console.warn('[AI] Init failed:', e);
    }
  }

  // ── Chat with streaming ──
  async chat(message, onChunk, onDone) {
    if (this.isStreaming) return;

    this.chatHistory.push({ role: 'user', content: message });
    this.isStreaming = true;

    const stream = window.aegis.ai.chatStream(this.models.text, this.chatHistory, {});

    let fullResponse = '';

    stream.onChunk((chunk) => {
      if (chunk?.message?.content) {
        fullResponse += chunk.message.content;
        if (onChunk) onChunk(chunk.message.content, fullResponse);
      }
    });

    stream.onDone((result) => {
      this.chatHistory.push({ role: 'assistant', content: fullResponse });
      this.isStreaming = false;
      this._streamHandle = null;
      if (onDone) onDone(fullResponse);
    });

    this._streamHandle = stream;
  }

  cancelStream() {
    if (this._streamHandle) {
      this._streamHandle.cancel();
      this._streamHandle.cleanup();
      this._streamHandle = null;
      this.isStreaming = false;
    }
  }

  clearHistory() {
    this.chatHistory = [];
  }

  // ── Single-shot analysis prompts ──
  async analyzeSighting(sighting) {
    const prompt = `Analyze this UAP sighting report and provide your assessment:

Title: ${sighting.title || 'Unknown'}
Location: ${sighting.location || 'Unknown'}
Date: ${sighting.date_occurred || 'Unknown'}
Coordinates: ${sighting.latitude}, ${sighting.longitude}
Shape: ${sighting.shape || 'Unknown'}
Duration: ${sighting.duration || 'Unknown'}
Description: ${sighting.description || 'No description'}

Provide:
1. Classification assessment (known aircraft, natural phenomenon, unknown, etc.)
2. Probability analysis
3. Similar historical cases
4. Recommended follow-up investigations`;

    try {
      const result = await window.aegis.ai.chat(this.models.text, [
        { role: 'system', content: 'You are AEGIS, a tactical UAP analysis AI. Be precise, analytical, and evidence-based.' },
        { role: 'user', content: prompt },
      ]);
      return result?.message?.content || 'Analysis failed';
    } catch (e) {
      console.error('[AI] Analysis error:', e);
      return `Analysis error: ${e.message}`;
    }
  }

  // ── Image Analysis ──
  async analyzeImage(imagePath, prompt) {
    try {
      const result = await window.aegis.ai.analyzeImage(
        this.models.vision,
        imagePath,
        prompt || 'Analyze this image for any anomalous aerial phenomena. Describe what you see, identify any objects, and note anything unusual.'
      );
      return result?.message?.content || 'Vision analysis failed';
    } catch (e) {
      console.error('[AI] Vision error:', e);
      return `Vision error: ${e.message}`;
    }
  }

  // ── Generate Embeddings ──
  async embed(text) {
    try {
      return await window.aegis.ai.embed(text, this.models.embedding);
    } catch (e) {
      console.error('[AI] Embed error:', e);
      return null;
    }
  }

  // ── Generate Structured Report ──
  async generateReport(sighting, analysisResults) {
    const schema = {
      type: 'object',
      properties: {
        classification: { type: 'string', enum: ['known_aircraft', 'natural_phenomenon', 'drone', 'satellite', 'unknown_aerial', 'insufficient_data'] },
        confidence: { type: 'number', minimum: 0, maximum: 1 },
        summary: { type: 'string' },
        key_findings: { type: 'array', items: { type: 'string' } },
        recommended_actions: { type: 'array', items: { type: 'string' } },
        threat_level: { type: 'string', enum: ['none', 'low', 'moderate', 'high', 'critical'] },
      },
      required: ['classification', 'confidence', 'summary'],
    };

    try {
      const result = await window.aegis.ai.chatJSON(this.models.report, [
        { role: 'system', content: 'You are AEGIS intelligence analysis AI. Generate structured UAP assessment reports.' },
        { role: 'user', content: `Generate a structured assessment report for this sighting:\n\n${JSON.stringify(sighting, null, 2)}\n\nAnalysis results:\n${JSON.stringify(analysisResults, null, 2)}` },
      ], schema);
      return result;
    } catch (e) {
      console.error('[AI] Report generation error:', e);
      return null;
    }
  }
}

window.AIAssistant = AIAssistant;
