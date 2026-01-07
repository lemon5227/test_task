import React, {useState} from 'react'
import Setup from './Setup'

const BACKEND = process.env.REACT_APP_BACKEND_URL || ''

function Translate(){
  const [text, setText] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)

  async function doTranslate(){
    setLoading(true)
    try{
      const res = await fetch(`${BACKEND}/translate`,{
        method:'POST',
        headers: {'Content-Type':'application/json'},
        body: JSON.stringify({text})
      })
      const data = await res.json()
      // If backend returned a translation string that contains a JSON code block,
      // try to extract and parse it for nicer display.
      let parsed = null
      try{
        let raw = data.translation || ''
        // strip triple backticks and optional language markers
        const fenceMatch = raw.match(/```(?:json)?\n([\s\S]*)\n```/i)
        if(fenceMatch){
          raw = fenceMatch[1]
        }
        // Attempt to parse JSON
        const obj = JSON.parse(raw)
        parsed = obj
      }catch(e){
        parsed = null
      }
      setResult({...data, parsed})
    }catch(e){
      setResult({error:String(e)})
    }finally{setLoading(false)}
  }

  return (
    <div style={{padding:20}}>
      <h2>Translate</h2>
      <textarea value={text} onChange={e=>setText(e.target.value)} rows={6} cols={60} placeholder="输入中文..." />
      <br />
      <button onClick={doTranslate} disabled={loading}>Translate</button>
      <div style={{marginTop:10}}>
        {loading && <div>Translating…</div>}
        {result && (
          <div>
                {result.error ? <pre>{result.error}</pre> : (
              <div>
                <h3>English</h3>
                <div>{result.parsed ? result.parsed.translation : result.translation}</div>
                <h4>Keywords</h4>
                <div>{(result.parsed?.keywords || result.keywords || []).join(', ')}</div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}

export default function App(){
  return (
    <div>
      <h1 style={{padding:20}}>AI Translate</h1>
      <div style={{display:'flex', gap:20}}>
        <div style={{flex:1}}>
          <Setup />
        </div>
        <div style={{flex:2}}>
          <Translate />
        </div>
      </div>
    </div>
  )
}
