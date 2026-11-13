import makeWASocket, { DisconnectReason, useMultiFileAuthState, jidNormalizedUser } from '@whiskeysockets/baileys';
import pino from 'pino';
import qrTerminal from 'qrcode-terminal';

const { MAX_BRIDGE_URL = 'http://127.0.0.1:8000', MAX_BRIDGE_TOKEN,
  MAX_WHATSAPP_USER, MAX_WHATSAPP_STATE = './session' } = process.env;
if (!MAX_BRIDGE_TOKEN || !/^\d+@s\.whatsapp\.net$/.test(MAX_WHATSAPP_USER ?? '')) {
  throw new Error('Set MAX_BRIDGE_TOKEN and MAX_WHATSAPP_USER');
}

const logger = pino({ level: 'silent' });
let socket;
let status = 'offline';
let sending = false;
let inbound = Promise.resolve();

async function bridge(path, body = {}, method = 'POST') {
  const response = await fetch(new URL('/internal/whatsapp/' + path, MAX_BRIDGE_URL), {
    method,
    headers: { Authorization: 'Bearer ' + MAX_BRIDGE_TOKEN, 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(path === 'inbound' ? 180000 : 10000),
  });
  if (!response.ok) throw new Error('Max bridge returned ' + response.status);
  return response.json();
}

async function connect() {
  const { state, saveCreds } = await useMultiFileAuthState(MAX_WHATSAPP_STATE);
  const current = makeWASocket({ auth: state, logger, syncFullHistory: false, markOnlineOnConnect: false });
  socket = current;
  current.ev.on('creds.update', saveCreds);
  current.ev.on('connection.update', ({ connection, lastDisconnect, qr }) => {
    if (qr) {
      status = 'pairing_required';
      if (process.stdout.isTTY) qrTerminal.generate(qr, { small: true });
    }
    if (connection === 'open') status = 'connected';
    if (connection === 'close') {
      const loggedOut = lastDisconnect?.error?.output?.statusCode === DisconnectReason.loggedOut;
      status = loggedOut ? 'pairing_required' : 'offline';
      if (!loggedOut) setTimeout(() => connect().catch(console.error), 5000);
    }
  });
  current.ev.on('messages.upsert', ({ messages, type }) => {
    if (type !== 'notify') return;
    for (const message of messages) {
      const { fromMe, remoteJid, id } = message.key;
      if (fromMe || !id || !remoteJid || jidNormalizedUser(remoteJid) !== MAX_WHATSAPP_USER) continue;
      const text = message.message?.conversation ?? message.message?.extendedTextMessage?.text;
      if (text?.trim()) {
        inbound = inbound.then(() => bridge('inbound', { id, text })).catch(console.error);
      }
    }
  });
}

async function tick() {
  if (sending) return;
  sending = true;
  try {
    await bridge('status', { state: status });
    if (status !== 'connected') return;
    const { item } = await bridge('claim');
    if (!item) return;
    let result = 'uncertain';
    try {
      await socket.sendMessage(MAX_WHATSAPP_USER, { text: item.text });
      result = 'submitted';
    } finally {
      await bridge('result/' + encodeURIComponent(item.id), { state: result }, 'PUT');
    }
  } finally {
    sending = false;
  }
}

await connect();
setInterval(() => tick().catch(console.error), 5000);
