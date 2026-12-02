// Stub of the parts of Jira Cloud's REST API that the integration uses. It has one issue,
// WEB-1, and only accepts the credentials below.
import http from 'node:http'

const AUTH = `Basic ${Buffer.from('verify@example.com:verify-jira-token').toString('base64')}`
const API = '/rest/api/3'

const doc = (text) => ({
  type: 'doc',
  version: 1,
  content: [{ type: 'paragraph', content: [{ type: 'text', text }] }],
})

export function startFakeJira(log) {
  const comments = []
  const server = http.createServer(async (req, res) => {
    let raw = ''
    for await (const chunk of req) raw += chunk
    const { pathname } = new URL(req.url, 'http://localhost')
    const authorized = req.headers.authorization === AUTH
    // Not the header, in case someone enters a real token
    log({ request: `${req.method} ${req.url}`, authorized, body: raw ? JSON.parse(raw) : undefined })

    const send = (status, body) => {
      res.writeHead(status, { 'Content-Type': 'application/json' })
      res.end(JSON.stringify(body))
    }
    if (!authorized) return send(401, { errorMessages: ['Stub: wrong credentials'] })
    switch (`${req.method} ${pathname}`) {
      case `GET ${API}/issue/WEB-1`:
        return send(200, {
          key: 'WEB-1',
          fields: {
            summary: 'Stub issue: the login page is broken',
            status: { name: 'To Do' },
            description: doc('It shows an error.'),
          },
        })
      case `GET ${API}/issue/WEB-1/comment`:
        return send(200, { comments: [...comments].reverse(), total: comments.length })
      case `POST ${API}/issue/WEB-1/comment`:
        comments.push({
          author: { displayName: 'Verify' },
          created: new Date().toISOString(),
          body: JSON.parse(raw).body,
        })
        return send(201, { id: String(comments.length) })
      default:
        return send(404, { errorMessages: [`Stub: no ${req.method} ${pathname}`] })
    }
  })
  return new Promise((resolve, reject) => {
    server.on('error', reject)
    server.listen(0, '127.0.0.1', () => resolve(server))
  })
}
