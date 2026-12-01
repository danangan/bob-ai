// OpenAI-compatible stub. The user's message picks the scenario: [calc], [code], [slow],
// [fail], or a plain reply. It never calls tools that run commands or use the network.
import http from 'node:http'

const MODELS = ['verify-model', 'verify-model-2']
const SLOW_MS = 120_000
const CODE_REPLY = `Stub reply: code. Call \`add\` with **two numbers**:

\`\`\`js
function add(a, b) {
  // A long line, which should scroll inside the block instead of making the whole page wider than the window
  return a + b;
}
\`\`\`

See [the docs](https://example.com/docs).`

function answer(messages) {
  const lastUser = messages.findLastIndex((m) => m.role === 'user')
  const prompt = JSON.stringify(messages[lastUser]?.content ?? '')
  const tool = messages.slice(lastUser + 1).find((m) => m.role === 'tool')
  if (prompt.includes('[fail]')) return { scenario: 'fail' }
  if (prompt.includes('[slow]')) return { scenario: 'slow', content: 'Stub reply: slow' }
  if (prompt.includes('[code]')) return { scenario: 'code', content: CODE_REPLY }
  if (!prompt.includes('[calc]')) return { scenario: 'plain', content: 'Stub reply: ok' }
  if (tool) return { scenario: 'calc', content: `Stub reply: calculator returned ${tool.content}` }
  return {
    scenario: 'calc',
    content: null,
    tool_calls: [
      {
        index: 0,
        id: 'call_verify',
        type: 'function',
        function: { name: 'calculator', arguments: '{"expression":"6*7"}' },
      },
    ],
  }
}

export function startFakeLLM(log) {
  const server = http.createServer(async (req, res) => {
    let raw = ''
    for await (const chunk of req) raw += chunk
    const send = (status, body) => {
      res.writeHead(status, { 'Content-Type': 'application/json' })
      res.end(JSON.stringify(body))
    }
    const auth = req.headers.authorization
    if (req.method === 'GET' && req.url === '/v1/models') {
      log({ path: req.url, auth })
      return send(200, { object: 'list', data: MODELS.map((id) => ({ id, object: 'model' })) })
    }
    if (req.method !== 'POST' || req.url !== '/v1/chat/completions') {
      log({ path: req.url, unsupported: true })
      return send(404, { error: { message: `Stub doesn't support ${req.method} ${req.url}` } })
    }

    const { messages, model, stream } = JSON.parse(raw)
    const { scenario, ...message } = answer(messages)
    log({ path: req.url, auth, model, scenario, stream: Boolean(stream) })
    if (scenario === 'fail') return send(400, { error: { message: 'Stub LLM failure' } })
    if (scenario === 'slow') {
      await new Promise((resolve) => {
        const timer = setTimeout(resolve, SLOW_MS)
        res.on('close', () => {
          clearTimeout(timer)
          resolve()
        })
      })
      if (res.destroyed) return
    }

    const base = { id: 'chatcmpl-verify', created: Math.floor(Date.now() / 1000), model }
    const finish_reason = message.tool_calls ? 'tool_calls' : 'stop'
    if (!stream) {
      return send(200, {
        ...base,
        object: 'chat.completion',
        choices: [{ index: 0, message: { role: 'assistant', ...message }, finish_reason }],
        usage: { prompt_tokens: 10, completion_tokens: 5, total_tokens: 15 },
      })
    }
    res.writeHead(200, { 'Content-Type': 'text/event-stream' })
    for (const choice of [
      { index: 0, delta: { role: 'assistant', ...message }, finish_reason: null },
      { index: 0, delta: {}, finish_reason },
    ]) {
      res.write(
        `data: ${JSON.stringify({ ...base, object: 'chat.completion.chunk', choices: [choice] })}\n\n`,
      )
    }
    res.end('data: [DONE]\n\n')
  })
  return new Promise((resolve, reject) => {
    server.on('error', reject)
    server.listen(0, '127.0.0.1', () => resolve(server))
  })
}
