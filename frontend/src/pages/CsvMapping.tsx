// CSV statements: when Docs does not recognise the layout of a bank's CSV export, the person assigns the columns once
// (date, amount or debit/credit, name, IBAN, purpose …) with a preview of the first rows; Docs remembers the mapping for
// the account. Presets set the conventions of common European exports.
import { useEffect, useState } from 'react'
import { http } from '../lib/http'
import { fmtDate } from '../lib/docs'
import { fmtAmount } from '../lib/format'
import { useBusy, useLoad } from '../lib/hooks'
import { t, type Key } from '../i18n'
import { applyGuess, type CsvMap, type CsvPreview } from '../lib/csv'

export type { CsvMap, CsvPreview }

type Options = { presets: { key: string; label: string }[]; fields: string[]; date_formats: string[]; encodings: string[]; delimiters: string[] }

const DELIM: Record<string, string> = { ';': ';', ',': ',', '\t': 'Tab', '|': '|' }

export function CsvMapping({ accountId, file, first, currency, onImported, onCancel }: {
  accountId: string; file: File; first?: CsvPreview | null; currency: string; onImported: (r: { new: number; duplicates: number; proposals: number }) => void; onCancel: () => void
}) {
  const opts = useLoad(() => http.get<Options>('/banking/csv-presets'), [])
  const [preview, setPreview] = useState<CsvPreview | null>(first ?? null)
  const [map, setMap] = useState<CsvMap | null>(first?.mapping ?? null)
  const [preset, setPreset] = useState<string | null>(null)
  const [touched] = useState(() => new Set<string>())
  const [busy, run] = useBusy()
  // a new preview whenever the mapping changes (or the preset: then the server guesses the columns again)
  useEffect(() => {
    const ctl = new AbortController()
    const id = setTimeout(async () => {
      const fd = new FormData(); fd.append('file', file, file.name)
      if (preset) fd.append('preset', preset)
      else if (map) fd.append('mapping', JSON.stringify(map))
      try {
        const p = await http.form<CsvPreview>(`/accounts/${accountId}/csv-preview`, fd, { signal: ctl.signal })
        setPreview(p)
        if (preset) { setPreset(null); setMap(p.mapping) }
        else if (map) { const next = applyGuess(map, p.guess, touched); if (next) setMap(next) }
      } catch (e) { if ((e as Error).name !== 'AbortError') setPreview(p => p && { ...p, complete: false, error: (e as Error).message }) }
    }, 300)
    return () => { clearTimeout(id); ctl.abort() }
  }, [accountId, file, map, preset, touched])
  if (!map) return <p className="muted loading" role="status">{t('loading')}</p>
  const header = preview?.header ?? []
  const set = (patch: Partial<CsvMap>) => setMap({ ...map, ...patch })
  const choose = (patch: Partial<CsvMap>) => { Object.keys(patch).forEach(k => touched.add(k)); set(patch) }
  const confirmed = map.confirmed ?? []
  const confirm = (what: string, on: boolean) => set({ confirmed: on ? [...confirmed.filter(x => x !== what), what] : confirmed.filter(x => x !== what) })
  const setCol = (field: string, value: string | string[]) => {
    const columns = { ...map.columns }
    if (!value || (Array.isArray(value) && !value.length)) delete columns[field]; else columns[field] = value
    set({ columns })
  }
  const purposes = ([] as string[]).concat(map.columns.purpose ?? [])
  const o = opts.data
  const submit = () => run(async () => {
    const fd = new FormData(); fd.append('file', file, file.name); fd.append('mapping', JSON.stringify(map))
    onImported(await http.form(`/accounts/${accountId}/import`, fd))
  })
  return (
    <div className="card col csvmap" style={{ gap: 12 }}>
      <b>{t('bankCsvTitle')}</b>
      <p className="small muted" style={{ margin: 0 }}>{t('bankCsvHint')}</p>
      <div className="row">
        <label className="f">{t('bankCsvPreset')}
          <select className="field" value={map.preset ?? ''} onChange={e => setPreset(e.target.value || null)}>
            <option value="">—</option>
            {o?.presets.map(p => <option key={p.key} value={p.key}>{p.label}</option>)}
          </select>
        </label>
        <label className="f">{t('bankCsvDelimiter')}
          <select className="field" value={map.delimiter} onChange={e => set({ delimiter: e.target.value })}>
            {(o?.delimiters ?? Object.keys(DELIM)).map(d => <option key={d} value={d}>{DELIM[d] ?? d}</option>)}
          </select>
        </label>
        <label className="f">{t('bankCsvEncoding')}
          <select className="field" value={map.encoding} onChange={e => set({ encoding: e.target.value })}>
            {(o?.encodings ?? [map.encoding]).map(x => <option key={x} value={x}>{x}</option>)}
          </select>
        </label>
        <label className="f">{t('bankCsvHeader')}
          <input className="field" type="number" min={0} max={100} style={{ width: 90 }} value={map.header_row} onChange={e => set({ header_row: Math.max(0, Number(e.target.value) || 0) })} />
        </label>
        <label className="f">{t('bankCsvDecimal')}
          <select className="field" value={map.decimal} onChange={e => choose({ decimal: e.target.value })}>
            <option value=",">{t('bankCsvComma')}</option><option value=".">{t('bankCsvPoint')}</option>
          </select>
        </label>
        <label className="f">{t('bankCsvDate')}
          <select className="field" value={map.date_format} onChange={e => choose({ date_format: e.target.value })}>
            {(o?.date_formats ?? [map.date_format]).map(x => <option key={x} value={x}>{x}</option>)}
          </select>
        </label>
      </div>
      <div className="kv">
        {(o?.fields ?? []).filter(f => f !== 'purpose').map(f => (
          <label key={f} className="f">{t(`bankF_${f}` as Key)}
            <select className="field" value={String(map.columns[f] ?? '')} onChange={e => setCol(f, e.target.value)}>
              <option value="">{t('bankCsvNone')}</option>
              {header.map((h, i) => <option key={`${h}-${i}`} value={h}>{h}</option>)}
            </select>
          </label>
        ))}
      </div>
      <fieldset className="col" style={{ gap: 4 }}>
        <legend className="small">{t('bankF_purpose')}</legend>
        <div className="row small">{header.map((h, i) => (
          <label key={`${h}-${i}`} className="chip"><input type="checkbox" checked={purposes.includes(h)}
            onChange={e => setCol('purpose', e.target.checked ? [...purposes, h] : purposes.filter(x => x !== h))} /> {h}</label>
        ))}</div>
      </fieldset>
      {preview && (
        <div className="col" style={{ gap: 6 }}>
          <b className="small">{t('bankCsvPreview')}</b>
          <div className="table-wrap">
            <table className="small">
              <thead><tr><th>{t('bankF_booking_date')}</th><th>{t('amount')}</th><th>{t('bankF_name')}</th><th>{t('bankPurpose')}</th><th>{t('bankCsvRaw')}</th></tr></thead>
              <tbody>{preview.rows.map((r, i) => {
                const p = preview.parsed[i]
                return (
                  <tr key={i}>
                    {p && !p.error ? <>
                      <td className="mono">{fmtDate(p.booking_date)}</td>
                      <td className={`mono${p.flag ? ' warn-text' : ''}`} title={p.flag ?? undefined}>{p.flag ? '⚠ ' : ''}{p.amount != null ? fmtAmount(Number(p.amount), p.currency || currency) : ''}</td>
                      <td>{p.name}</td><td>{p.purpose}</td>
                    </> : <td colSpan={4} className="warn">{p?.error ?? '—'}</td>}
                    <td className="mono muted ellipsis" style={{ maxWidth: 260 }}>{r.join(' | ')}</td>
                  </tr>
                )
              })}</tbody>
            </table>
          </div>
          {(preview.issues ?? []).map(x => <div key={x} className="small warnbox" role="alert">{x}</div>)}
          {((preview.issues ?? []).length > 0 || confirmed.length > 0) && <div className="row small">
            <label className="check"><input type="checkbox" checked={confirmed.includes('decimal')} onChange={e => confirm('decimal', e.target.checked)} />{t('rv3CsvConfirmDecimal', map.decimal === ',' ? '1.234,56' : '1,234.56')}</label>
            <label className="check"><input type="checkbox" checked={confirmed.includes('date_format')} onChange={e => confirm('date_format', e.target.checked)} />{t('rv3CsvConfirmDate', map.date_format)}</label>
          </div>}
          <div className={`small ${preview.complete ? 'ok' : 'warn'}`} role="status">{preview.complete ? `✓ ${t('bankCsvOk')}` : preview.error}</div>
        </div>
      )}
      <div className="row">
        <button className="btn primary" disabled={busy || !preview?.complete} onClick={submit}>⬆ {busy ? t('processing') : t('bankCsvImport')}</button>
        <button className="btn ghost" onClick={onCancel}>{t('back')}</button>
      </div>
    </div>
  )
}
