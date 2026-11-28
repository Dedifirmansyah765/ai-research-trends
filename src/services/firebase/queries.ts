import { get, ref } from 'firebase/database'
import { database } from './client'

// Pembacaan satu kali per node (get), di-cache selama sesi. Tidak ada listener realtime.
const cache = new Map<string, Promise<unknown>>()

export function readNode<T>(path: string): Promise<T | null> {
  if (!database) return Promise.reject(new Error('firebase-not-configured'))
  let p = cache.get(path)
  if (!p) {
    p = get(ref(database, path)).then((s) => s.val()).catch((err) => { cache.delete(path); throw err })
    cache.set(path, p)
  }
  return p as Promise<T | null>
}
