import { initializeApp } from 'firebase/app'
import { getDatabase } from 'firebase/database'

const e = import.meta.env
export const firebaseConfigured = Boolean(e.VITE_FIREBASE_DATABASE_URL && e.VITE_FIREBASE_API_KEY)
export const database = firebaseConfigured
  ? getDatabase(initializeApp({
      apiKey: e.VITE_FIREBASE_API_KEY, authDomain: e.VITE_FIREBASE_AUTH_DOMAIN,
      databaseURL: e.VITE_FIREBASE_DATABASE_URL, projectId: e.VITE_FIREBASE_PROJECT_ID,
      storageBucket: e.VITE_FIREBASE_STORAGE_BUCKET, messagingSenderId: e.VITE_FIREBASE_MESSAGING_SENDER_ID,
      appId: e.VITE_FIREBASE_APP_ID,
    }))
  : null
