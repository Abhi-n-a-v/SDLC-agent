import assert from 'node:assert/strict';
import test from 'node:test';
import { api } from './api.js';

test('lists installed Ollama models with model metadata', async () => {
  const originalFetch = globalThis.fetch;
  const responseData = {
    connection_status: 'connected',
    target_model: 'granite:2b',
    models: [{ name: 'granite:2b', size: 1234 }],
  };
  let requestedUrl;

  globalThis.fetch = async (url) => {
    requestedUrl = url;
    return Response.json(responseData);
  };

  try {
    assert.deepEqual(await api.getOllamaModels(), responseData);
    assert.equal(requestedUrl, '/api/settings/models');
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test('switches to the selected installed model', async () => {
  const originalFetch = globalThis.fetch;
  let requestUrl;
  let requestOptions;

  globalThis.fetch = async (url, options) => {
    requestUrl = url;
    requestOptions = options;
    return Response.json({ model: 'granite:2b' });
  };

  try {
    const result = await api.setModel('granite:2b');
    assert.equal(requestUrl, '/api/settings/model');
    assert.equal(requestOptions.method, 'POST');
    assert.deepEqual(JSON.parse(requestOptions.body), { model: 'granite:2b' });
    assert.equal(result.model, 'granite:2b');
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test('surfaces the backend error when a model cannot be selected', async () => {
  const originalFetch = globalThis.fetch;
  globalThis.fetch = async () =>
    Response.json(
      { detail: "Model 'missing:latest' is not installed in Ollama." },
      { status: 422 },
    );

  try {
    await assert.rejects(
      api.setModel('missing:latest'),
      /not installed in Ollama/,
    );
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test('tests the local Ollama connection endpoint', async () => {
  const originalFetch = globalThis.fetch;
  let requestedUrl;
  globalThis.fetch = async (url) => {
    requestedUrl = url;
    return Response.json({ connection_status: 'connected' });
  };

  try {
    const result = await api.testOllamaConnection();
    assert.equal(requestedUrl, '/api/settings/model/test');
    assert.equal(result.connection_status, 'connected');
  } finally {
    globalThis.fetch = originalFetch;
  }
});
