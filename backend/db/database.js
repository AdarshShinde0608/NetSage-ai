const initSqlJs = require('sql.js');
const path = require('path');
const fs = require('fs');

const DB_PATH = process.env.DB_PATH
  ? path.resolve(process.env.DB_PATH)
  : path.join(__dirname, 'netsage.sqlite');

let _wrapped = null;     // single global instance
let _initPromise = null; // prevent double-init

async function initDb() {
  const SQL = await initSqlJs();
  let rawDb;
  if (fs.existsSync(DB_PATH)) {
    const buf = fs.readFileSync(DB_PATH);
    rawDb = new SQL.Database(buf);
  } else {
    rawDb = new SQL.Database();
  }
  _wrapped = wrapDb(rawDb);
  return _wrapped;
}

function saveDb() {
  if (!_wrapped || !_wrapped._raw) return;
  const data = _wrapped._raw.export();
  const dir = path.dirname(DB_PATH);
  if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(DB_PATH, Buffer.from(data));
}

/**
 * Returns the wrapped db singleton, initialising once if needed.
 */
async function getDb() {
  if (_wrapped) return _wrapped;
  if (!_initPromise) _initPromise = initDb();
  return _initPromise;
}

function wrapDb(raw) {
  const wrapper = {
    _raw: raw,

    exec(sql) {
      raw.run(sql);
      saveDb();
    },

    prepare(sql) {
      return {
        run(...params) {
          const stmt = raw.prepare(sql);
          stmt.run(params.flat());
          stmt.free();
          saveDb();
        },
        get(...params) {
          const stmt = raw.prepare(sql);
          stmt.bind(params.flat());
          const has = stmt.step();
          if (!has) { stmt.free(); return undefined; }
          const row = stmt.getAsObject();
          stmt.free();
          return row;
        },
        all(...params) {
          const rows = [];
          const stmt = raw.prepare(sql);
          stmt.bind(params.flat());
          while (stmt.step()) rows.push(stmt.getAsObject());
          stmt.free();
          return rows;
        },
      };
    },

    transaction(fn) {
      return (items) => {
        raw.run('BEGIN');
        try {
          fn(items);
          raw.run('COMMIT');
          saveDb();
        } catch (e) {
          raw.run('ROLLBACK');
          throw e;
        }
      };
    },

    pragma() {},
  };
  return wrapper;
}

module.exports = { getDb, saveDb };
