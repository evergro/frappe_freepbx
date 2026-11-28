// Decision 6: only one browser tab holds the phone, so the extension registers once and only
// that tab rings. The holder writes a heartbeat to localStorage. Background tabs run timers at
// most once a minute, so a lock counts as stale only after 75 seconds without a beat.
const KEY = "freepbx-phone-tab";
const BEAT_MS = 20000;
const STALE_MS = 75000;

export class TabLock {
	constructor({ storage, now = () => Date.now(), tabId = Math.random().toString(36).slice(2) }) {
		Object.assign(this, { storage, now, tabId, held: false });
	}

	read() {
		try {
			return JSON.parse(this.storage.getItem(KEY));
		} catch {
			return null;
		}
	}

	get isFree() {
		const lock = this.read();
		return !lock || lock.tabId === this.tabId || this.now() - lock.beat > STALE_MS;
	}

	tryAcquire() {
		if (this.isFree) this.take();
		return this.held;
	}

	take() {
		this.held = true;
		this.beat();
		clearInterval(this.timer);
		this.timer = setInterval(() => this.beat(), BEAT_MS);
	}

	beat() {
		this.storage.setItem(KEY, JSON.stringify({ tabId: this.tabId, beat: this.now() }));
	}

	release() {
		clearInterval(this.timer);
		if (this.held && this.read()?.tabId === this.tabId) this.storage.removeItem(KEY);
		this.held = false;
	}

	// Called with a `storage` event from another tab. Returns "lost", "free" or null.
	getChange(event) {
		if (event.key !== KEY) return null;
		const lock = this.read();
		if (this.held && lock?.tabId !== this.tabId) {
			clearInterval(this.timer);
			this.held = false;
			return "lost";
		}
		return !this.held && !lock ? "free" : null;
	}
}
