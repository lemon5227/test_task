import React, {useState} from 'react'

const BACKEND = process.env.REACT_APP_BACKEND_URL || ''

export default function Setup(){
  const [apiKey, setApiKey] = useState('')
  const [msg, setMsg] = useState('')
  const [saved, setSaved] = useState(false)

  async function submit(e){
    e.preventDefault()
    setMsg('')
    try{
      const res = await fetch(`${BACKEND}/set_api_key`,{
        method:'POST',
        headers: {
          'Content-Type':'application/json'
        },
        body: JSON.stringify({api_key: apiKey})
      })
      const data = await res.json()
      if(res.ok) setMsg('API key validated and saved')
      else setMsg(JSON.stringify(data))
      if(res.ok) setSaved(true)
    }catch(e){
      setMsg(String(e))
    }
  }

  return (
    <div style={{padding:20}}>
      <h2>Setup</h2>
      <form onSubmit={submit}>
        <div style={{marginBottom:8}}>
          <label>API Key: </label>
          <input value={apiKey} onChange={e=>setApiKey(e.target.value)} style={{width:400}} disabled={saved} />
        </div>
        <button type="submit" disabled={saved}>Submit</button>
        {saved && <button type="button" onClick={()=>{setSaved(false); setMsg(''); setApiKey('')}} style={{marginLeft:8}}>Change</button>}
      </form>
      <div style={{marginTop:10}}>{msg}</div>
    </div>
  )
}
