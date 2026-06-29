const express = require('express');
const app = express();

function requireAuth(req, res, next) { next(); }

app.get('/health', (req, res) => res.json({ ok: true }));
app.get('/api/users/:id', requireAuth, (req, res) => res.json(loadUser(req.params.id)));
app.post('/admin/reset', (req, res) => res.json({ done: true }));

module.exports = app;
