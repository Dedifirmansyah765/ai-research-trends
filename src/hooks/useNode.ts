import { useEffect, useState } from 'react'
import { readNode } from '../services/firebase/queries'

export function useNode<T>(path: string) {
  const [state, set] = useState<{ data: T | null; loading: boolean; error: string | null }>({ data: null, loading: true, error: null })
  useEffect(() => {
    let live = true
    set({ data: null, loading: true, error: null })
    readNode<T>(path).then((data) => live && set({ data, loading: false, error: null }),
      (e: Error) => live && set({ data: null, loading: false, error: e.message }))
    return () => { live = false }
  }, [path])
  return state
}
