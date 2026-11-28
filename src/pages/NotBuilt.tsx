import { useI18n } from '../i18n'
export default function NotBuilt() { const { t } = useI18n(); return <p className="p-8 text-slate2">{t('notbuilt')}</p> }
