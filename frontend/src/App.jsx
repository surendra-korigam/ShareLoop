import React, { createContext, useContext, useEffect, useRef, useState } from 'react'
import { Routes, Route, Navigate, Link, useNavigate, useParams } from 'react-router-dom'
import { Search, Plus, Package, MapPin, CalendarDays, Bell, LogOut, User, CheckCircle2, Compass, ShieldCheck } from 'lucide-react'
import api from './api'
import { MapContainer, TileLayer, Marker, Popup } from 'react-leaflet'

const AuthContext = createContext(null)
const useAuth = () => useContext(AuthContext)
const money = n => `₹${Number(n || 0).toFixed(0)}`
const mediaUrl = path => !path ? '' : path.startsWith('http') ? path : `${(import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api').replace('/api', '')}${path}`
const mapsUrl = address => `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(address || '')}`
function AuthProvider({children}) {
  const [user,setUser] = useState(null)
  const [loading,setLoading] = useState(true)
  useEffect(()=>{ if(localStorage.getItem('shareloop_access')) api.get('/auth/me/').then(r=>setUser(r.data.user)).catch(()=>localStorage.removeItem('shareloop_access')).finally(()=>setLoading(false)); else setLoading(false) },[])
  const login = async (username,password) => {
    const {data}=await api.post('/auth/token/',{username,password})
    localStorage.setItem('shareloop_access',data.access); localStorage.setItem('shareloop_refresh',data.refresh)
    const me=await api.get('/auth/me/'); setUser(me.data.user)
  }
  const logout=()=>{localStorage.removeItem('shareloop_access');localStorage.removeItem('shareloop_refresh');setUser(null)}
  return <AuthContext.Provider value={{user,loading,login,logout,setUser}}>{children}</AuthContext.Provider>
}
function Shell({children}) {
  const {user,logout}=useAuth()
  return <div className="app"><header className="topbar"><Link className="brand" to="/">◉ ShareLoop</Link><nav><Link to="/">Explore</Link>{user&&<><Link to="/bookings">My bookings</Link><Link to="/mine">My listings</Link><Link to="/notifications">Notifications</Link><Link to="/profile">Profile</Link></>}</nav><div className="navright">{user?<><span className="welcome">Hi, {user.first_name||user.username}</span><button className="iconbtn" onClick={logout} title="Logout"><LogOut size={17}/></button></>:<Link className="btn small" to="/login">Sign in</Link>}</div></header><main>{children}</main><footer>ShareLoop · Share more. Spend less. Waste nothing.</footer></div>
}
function Protected({children}) { const {user,loading}=useAuth(); if(loading)return <div className="center">Loading…</div>; return user?children:<Navigate to="/login"/> }
function Login() {
  const {login}=useAuth(), nav=useNavigate(); const [username,S]=useState(''),[password,P]=useState(''),[error,E]=useState('')
  const submit=async e=>{e.preventDefault();E('');try{await login(username,password);nav('/')}catch{E('Login failed. Check your username and password.')}} 
  return <div className="authwrap"><form className="panel auth" onSubmit={submit}><div className="eyebrow">WELCOME BACK</div><h1>Sign in to ShareLoop</h1><p className="muted">Borrow what you need. Share what you have.</p>{error&&<div className="error">{error}</div>}<label>Username<input value={username} onChange={e=>S(e.target.value)} required/></label><label>Password<input type="password" value={password} onChange={e=>P(e.target.value)} required/></label><button className="btn full">Sign in</button><p className="muted">New here? <Link to="/register">Create an account</Link></p></form></div>
}
function Register() {
  const nav=useNavigate(); const [form,F]=useState({username:'',email:'',first_name:'',last_name:'',community:'',password:''}),[error,E]=useState('')
  const change=e=>F({...form,[e.target.name]:e.target.value})
  const submit=async e=>{e.preventDefault();try{await api.post('/auth/register/',form);nav('/login')}catch(err){E(JSON.stringify(err.response?.data||'Registration failed'))}}
  return <div className="authwrap"><form className="panel auth" onSubmit={submit}><div className="eyebrow">JOIN THE COMMUNITY</div><h1>Create your account</h1>{error&&<div className="error">{error}</div>}{[['username','Username'],['email','Email'],['first_name','First name'],['last_name','Last name'],['community','College / workplace / community'],['password','Password']].map(([name,label])=><label key={name}>{label}<input name={name} type={name==='password'?'password':'text'} value={form[name]} onChange={change} required={['username','email','password'].includes(name)}/></label>)}<button className="btn full">Create account</button><p className="muted">Already registered? <Link to="/login">Sign in</Link></p></form></div>
}
async function fetchAllResources(params = {}) {
  const collected = []
  let page = 1
  while (true) {
    const response = await api.get('/resources/', { params: { ...params, page } })
    const data = response.data
    if (Array.isArray(data)) return [...collected, ...data]
    collected.push(...(data.results || []))
    if (!data.next) break
    page += 1
  }
  return collected
}

function Home() {
  const {user}=useAuth()
  const [items,I]=useState([]),[cats,C]=useState([]),[q,Q]=useState(''),[category,K]=useState(''),[loading,L]=useState(true),[error,E]=useState('')
  useEffect(()=>{api.get('/categories/').then(r=>C(r.data.results||r.data)).catch(()=>C([]))},[])
  useEffect(()=>{
    let active=true
    L(true); E('')
    fetchAllResources({q,category})
      .then(data=>{if(active)I(data)})
      .catch(()=>{if(active){I([]);E('Could not load resources. Check that the Django backend is running.')}})
      .finally(()=>{if(active)L(false)})
    return ()=>{active=false}
  },[q,category])
  return <>
    <section className="hero">
      <div>
        <div className="eyebrow">THE COMMUNITY SHARING MARKETPLACE</div>
        <h1>Good things are<br/><span>better when shared.</span></h1>
        <p>Find useful things nearby, lend what you don't use, and make your community more resourceful.</p>
        <div className="heroactions"><a className="btn" href="#explore">Explore resources</a>{user&&<Link className="btn secondary" to="/add">List an item <Plus size={16}/></Link>}</div>
        <div className="trust"><ShieldCheck size={16}/> Community-powered · Booking verified · Location sharing by consent</div>
      </div>
      <div className="heroart"><div className="orbit orbit1"></div><div className="orbit orbit2"></div><div className="floating f1">📷 <b>Camera</b><small>Ready to share</small></div><div className="floating f2">📚 <b>Books</b><small>Pass knowledge on</small></div><div className="floating f3">🚲 <b>Bicycle</b><small>Ride together</small></div><div className="bigcircle">♻️</div></div>
    </section>
    <section id="explore" className="section">
      <div className="sectionhead"><div><div className="eyebrow">DISCOVER YOUR COMMUNITY</div><h2>Explore available resources</h2><p className="muted">Browse all items shared by community members, including currently borrowed resources.</p></div>{user&&<Link className="btn" to="/add"><Plus size={17}/> Add a resource</Link>}</div>
      <div className="resource-summary"><span><Package size={17}/> <b>{items.length}</b> {items.length===1?'resource':'resources'} available</span><span>New listings appear first</span></div>
      <div className="filters"><div className="search"><Search size={18}/><input placeholder="Search books, cameras, tools…" value={q} onChange={e=>Q(e.target.value)}/></div><select value={category} onChange={e=>K(e.target.value)}><option value="">All categories</option>{cats.map(c=><option value={c.id} key={c.id}>{c.name}</option>)}</select></div>
      {error&&<div className="error">{error}</div>}
      {loading?<div className="empty">Loading all available resources…</div>:<div className="cards">{items.map(item=><ResourceCard item={item} key={item.id}/>)}</div>}
      {!loading&&!error&&!items.length&&<div className="empty">No available resources found. Clear your search or be the first to share something!</div>}
    </section>
    <section className="steps"><div><span>01</span><h3>Discover</h3><p>Search useful items in your community.</p></div><div><span>02</span><h3>Request</h3><p>Choose dates and send a booking request.</p></div><div><span>03</span><h3>Share safely</h3><p>Verify pickup and return with one-time codes.</p></div></section>
  </>
}
function ResourceCard({item}) {
  const {user}=useAuth(),nav=useNavigate()
  return <article className="resource card"><div className="resourceimage">{item.image?<img src={mediaUrl(item.image)} alt={item.title}/>:<span>📦</span>}</div><div className="resourcebody"><div className="tag">{item.category_name||'Community item'} · {item.available ? 'Available' : 'Currently borrowed'}</div><h3>{item.title}</h3><p>{item.description}</p><div className="resourcefoot"><span><MapPin size={14}/>{item.owner_pickup_address||'Address shared after approval'}</span><b>{item.is_free?'FREE':money(item.daily_rate)+'/day'}</b></div><div className="cardactions"><small>Shared by {item.owner?.username}</small><button className="btn small" onClick={()=>user?nav(`/resource/${item.id}`):nav('/login')}>View & request</button></div></div></article>
}
function AddResource() {
  const nav=useNavigate(),[cats,C]=useState([]),[err,E]=useState(''),[preview,P]=useState('')
  const [f,F]=useState({title:'',description:'',category:'',condition:'good',daily_rate:'0',deposit:'0',is_free:true,pickup_address:'',image:null})
  useEffect(()=>{api.get('/categories/').then(r=>C(r.data.results||r.data))},[])
  const change=e=>F({...f,[e.target.name]:e.target.type==='checkbox'?e.target.checked:e.target.value})
  const chooseImage=e=>{const file=e.target.files?.[0];if(!file)return;if(!['image/jpeg','image/png','image/webp'].includes(file.type)){E('Upload a JPG, PNG or WEBP product photo.');e.target.value='';return}if(file.size>5*1024*1024){E('Image must be 5 MB or smaller.');e.target.value='';return}F({...f,image:file});P(URL.createObjectURL(file));E('')}
  const submit=async e=>{e.preventDefault();E('');if(!f.image){E('Please upload a clear photo of the product.');return}
    const data=new FormData();Object.entries({...f,category:Number(f.category),daily_rate:f.is_free?0:f.daily_rate}).forEach(([k,v])=>{if(v!==null&&v!==undefined)data.append(k,v)})
    try{await api.post('/resources/',data,{headers:{'Content-Type':'multipart/form-data'}});nav('/mine')}catch(x){E(JSON.stringify(x.response?.data||'Could not save listing'))}
  }
  return <div className="formpage"><form className="panel" onSubmit={submit}><div className="eyebrow">SHARE SOMETHING</div><h1>List a resource</h1><p className="muted">Add a real photo so neighbours can recognise the exact item.</p>{err&&<div className="error">{err}</div>}
    <label>Product photo <span className="required">*</span><input type="file" accept="image/png,image/jpeg,image/webp" onChange={chooseImage} required/><small className="hint">JPG, PNG or WEBP · Maximum 5 MB</small></label>
    {preview&&<div className="uploadpreview"><img src={preview} alt="Product preview"/><span>Image preview</span></div>}
    <label>Item name<input name="title" value={f.title} onChange={change} required/></label><label>Description<textarea name="description" value={f.description} onChange={change} required/></label><div className="two"><label>Category<select name="category" value={f.category} onChange={change} required><option value="">Select category</option>{cats.map(c=><option value={c.id} key={c.id}>{c.name}</option>)}</select></label><label>Condition<select name="condition" value={f.condition} onChange={change}><option value="new">New</option><option value="good">Good</option><option value="fair">Fair</option><option value="worn">Worn</option></select></label></div><label>Owner pickup address<input name="pickup_address" value={f.pickup_address} onChange={change} required placeholder="Full address, area, city and PIN code"/><small className="hint">This exact address is shared with the borrower only after you accept their request. No latitude or longitude needed.</small></label><label className="check"><input type="checkbox" name="is_free" checked={f.is_free} onChange={change}/> Share for free</label>{!f.is_free&&<div className="two"><label>Daily price (₹)<input type="number" min="0.01" step="0.01" name="daily_rate" value={f.daily_rate} onChange={change} required/></label><label>Refundable deposit (₹)<input type="number" min="0" name="deposit" value={f.deposit} onChange={change}/></label></div>}<button className="btn full">Publish resource</button></form></div>
}
function ResourceDetail() {
  const {id}=useParams(),[item,I]=useState(null),[f,F]=useState({start_date:'',end_date:'',message:'',borrower_address_input:''}),[msg,M]=useState('')
  useEffect(()=>{api.get(`/resources/${id}/`).then(r=>I(r.data))},[id])
  const submit=async e=>{e.preventDefault();try{await api.post('/bookings/',{resource:Number(id),...f});M('Booking request sent to the owner.')}catch(x){M(JSON.stringify(x.response?.data||'Request failed'))}}
  if(!item)return <div className="center">Loading resource…</div>
  return <div className="detailgrid"><article className="panel"><div className="detailimage">{item.image?<img src={mediaUrl(item.image)} alt={item.title}/>:<span>📦</span>}</div><div className="tag">{item.category_name}</div><h1>{item.title}</h1><p>{item.description}</p><div className="detailfacts"><span>Condition <b>{item.condition}</b></span><span>Price <b>{item.is_free?'Free':money(item.daily_rate)+'/day'}</b></span><span>Deposit <b>{money(item.deposit)}</b></span><span>Pickup <b>Exact address shared after owner accepts</b></span></div><p className="muted">Listed by {item.owner?.username}</p></article><form className="panel" onSubmit={submit}><div className="eyebrow">BOOK THIS RESOURCE</div><h2>Request to borrow</h2>{!item.available&&<div className="error">This resource is currently borrowed or unavailable. You can still view its details, but cannot request it now.</div>}<label>Start date<input type="date" value={f.start_date} onChange={e=>F({...f,start_date:e.target.value})} required/></label><label>End date<input type="date" value={f.end_date} onChange={e=>F({...f,end_date:e.target.value})} required/></label>{f.start_date&&f.end_date&&<p className="hint">Estimated rental: {(() => {const days=Math.max(0,Math.round((new Date(f.end_date)-new Date(f.start_date))/86400000)+1);return `${days} day(s) × ${item.is_free?'₹0':money(item.daily_rate)} = ${money(item.is_free?0:Number(item.daily_rate)*days)}${Number(item.deposit||0)>0?` + ${money(item.deposit)} refundable deposit`:''}`})()}</p>}<label>Your pickup/delivery address<input value={f.borrower_address_input} onChange={e=>F({...f,borrower_address_input:e.target.value})} placeholder="Full address, area, city and PIN code" required/><small className="hint">Your address is shared with the owner only after they accept.</small></label><label>Message to owner<textarea value={f.message} onChange={e=>F({...f,message:e.target.value})} placeholder="Tell the owner how you plan to use it"/></label>{msg&&<div className="success">{msg}</div>}<button className="btn full" disabled={!item.available}>Send booking request</button></form></div>
}
function Bookings() {
 const {user}=useAuth()
 const [items,I]=useState([]),[err,E]=useState('')
 const load=()=>api.get('/bookings/').then(r=>I(r.data.results||r.data)).catch(()=>E('Could not load bookings'))
 useEffect(()=>{load()},[])
 const act=async(id,action)=>{try{let payload={};if(action==='accept'){const keep=window.confirm('Do you want to continue sharing this resource after it is returned?\n\nOK = Yes, republish it automatically.\nCancel = No, archive it after return.');payload={continue_sharing:keep};}const r=await api.post(`/bookings/${id}/${action}/`,payload);if(r.data.pickup_otp)alert(`Demo pickup OTP: ${r.data.pickup_otp}\nDemo return OTP: ${r.data.return_otp}`);load()}catch(e){alert(JSON.stringify(e.response?.data||'Action failed'))}}
 return <section className="section"><div className="eyebrow">YOUR ACTIVITY</div><h1>My bookings</h1><p className="muted">Requests you sent and requests for your resources.</p>{err&&<div className="error">{err}</div>}<div className="bookinglist">{items.map(b=><article className="panel booking" key={b.id}><div><div className="tag">Booking #{b.id}</div><h3>{b.resource_title}</h3><p className="muted">{b.start_date} → {b.end_date}</p><p>Borrower: {b.borrower?.username} · Owner: {b.owner?.username}</p><span className={`status ${b.status}`}>{b.status}</span>{['accepted','active','completed'].includes(b.status)&&<div className="addressshare"><p><b>Owner pickup address:</b> {b.owner_pickup_address||b.resource_address||'Not available'}</p>{(b.owner_pickup_address||b.resource_address)&&<a className="btn secondary small" href={mapsUrl(b.owner_pickup_address||b.resource_address)} target="_blank" rel="noopener noreferrer"><MapPin size={14}/> Find address</a>}<p><b>Borrower address:</b> {b.borrower_address||'Not available'}</p>{b.borrower_address&&<a className="btn secondary small" href={mapsUrl(b.borrower_address)} target="_blank" rel="noopener noreferrer"><MapPin size={14}/> Find address</a>}</div>}</div><div className="bookingactions">{b.status==='pending'&&b.owner?.id&&<button className="btn small" onClick={()=>act(b.id,'accept')}>Accept</button>}{b.status==='pending'&&<button className="btn secondary small" onClick={()=>act(b.id,'reject')}>Reject</button>}{['pending','accepted'].includes(b.status)&&<button className="btn secondary small" onClick={()=>act(b.id,'cancel')}>Cancel</button>}<Link className="btn small" to={`/tracking/${b.id}`}>Tracking & verify</Link></div></article>)}</div>{!items.length&&!err&&<div className="empty">No bookings yet. Explore resources to get started.</div>}</section>
}
function Mine() {
 const [items,I]=useState([])
 useEffect(()=>{api.get('/resources/mine/').then(r=>I(r.data)).catch(()=>I([]))},[])
 return <section className="section"><div className="sectionhead"><div><div className="eyebrow">YOUR CONTRIBUTION</div><h1>My listings</h1></div><Link className="btn" to="/add"><Plus size={16}/> Add resource</Link></div><div className="cards">{items.map(i=><ResourceCard item={i} key={i.id}/>)}</div>{!items.length&&<div className="empty">You haven't listed any resources yet.</div>}</section>
}
function Tracking() {
 const {id}=useParams(),[booking,B]=useState(null),[loc,L]=useState(null),[otp,O]=useState(''),[msg,M]=useState(''),watchRef=useRef(null)
 const load=()=>api.get(`/bookings/${id}/`).then(r=>B(r.data)).catch(()=>{})
 useEffect(()=>{load();const t=setInterval(()=>api.get(`/bookings/${id}/locations/`).then(r=>{const u=r.data.updates?.[0];if(u)L([u.latitude,u.longitude])}).catch(()=>{}),2500);return()=>{clearInterval(t);if(watchRef.current!==null)navigator.geolocation?.clearWatch(watchRef.current)}},[id])
 const start=async()=>{try{await api.post(`/bookings/${id}/start-tracking/`);if(!navigator.geolocation)throw Error('Geolocation is unavailable');if(watchRef.current!==null)navigator.geolocation.clearWatch(watchRef.current);watchRef.current=navigator.geolocation.watchPosition(async p=>{const d={latitude:p.coords.latitude,longitude:p.coords.longitude,accuracy:p.coords.accuracy};await api.post(`/bookings/${id}/location/`,d);L([d.latitude,d.longitude])},e=>M(e.message),{enableHighAccuracy:true});M('Location sharing is active. Keep this page open.')}catch(e){M(e.response?.data?.detail||e.message)}}
 const stop=async()=>{try{if(watchRef.current!==null){navigator.geolocation.clearWatch(watchRef.current);watchRef.current=null}await api.post(`/bookings/${id}/stop-tracking/`);M('Location sharing stopped.')}catch(e){M('Could not stop sharing.')}}
 const verify=async path=>{try{await api.post(`/bookings/${id}/${path}/`,{otp});M('Verification successful.');load()}catch(e){M(JSON.stringify(e.response?.data||'Verification failed'))}}
 if(!booking)return <div className="center">Loading booking…</div>
 return <section className="section"><div className="eyebrow">SAFE HANDOVER</div><h1>Booking #{id} · {booking.resource_title}</h1><p className="muted">Location sharing is opt-in. Only share while arranging this booking.</p>{booking.owner_pickup_address&&<div className="addressshare"><p><b>Owner pickup address:</b> {booking.owner_pickup_address}</p><a className="btn secondary small" href={mapsUrl(booking.owner_pickup_address)} target="_blank" rel="noopener noreferrer"><MapPin size={14}/> Find address</a></div>}{booking.borrower_address&&<div className="addressshare"><p><b>Borrower address:</b> {booking.borrower_address}</p><a className="btn secondary small" href={mapsUrl(booking.borrower_address)} target="_blank" rel="noopener noreferrer"><MapPin size={14}/> Find address</a></div>}<div className="trackgrid"><div className="panel"><h3><MapPin size={18}/> Live location</h3>{loc?<MapContainer center={loc} zoom={15} scrollWheelZoom style={{height:330,borderRadius:14}}><TileLayer attribution='&copy; OpenStreetMap' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"/><Marker position={loc}><Popup>Latest shared location</Popup></Marker></MapContainer>:<div className="mapplaceholder"><Compass size={38}/><p>Location appears here after the sharing participant starts sharing.</p></div>}<div className="buttonrow"><button className="btn" onClick={start}>Start sharing my location</button><button className="btn secondary" onClick={stop}>Stop sharing</button></div></div><div className="panel"><h3><ShieldCheck size={18}/> Pickup & return verification</h3><p className="muted">Enter the one-time code shared privately by the other participant.</p><label>Verification OTP<input value={otp} onChange={e=>O(e.target.value)} maxLength="6" placeholder="6-digit code"/></label><div className="buttonrow"><button className="btn" onClick={()=>verify('pickup-verify')}>Verify pickup</button><button className="btn secondary" onClick={()=>verify('return-verify')}>Verify return</button></div><div className="detailfacts"><span>Status <b>{booking.status}</b></span><span>Pickup verified <b>{booking.pickup_verified?'Yes':'No'}</b></span><span>Return verified <b>{booking.return_verified?'Yes':'No'}</b></span></div>{msg&&<div className="success">{msg}</div>}</div></div></section>
}
function Notifications(){const [n,N]=useState([]);useEffect(()=>{api.get('/notifications/').then(r=>N(r.data.results||r.data))},[]);return <section className="section"><h1>Notifications</h1>{n.map(x=><div className="panel notification" key={x.id}><Bell size={18}/><span>{x.message}</span><small>{new Date(x.created_at).toLocaleString()}</small></div>)}{!n.length&&<div className="empty">You're all caught up.</div>}</section>}
function Profile(){const [p,P]=useState({phone:'',bio:'',community:''}),[m,M]=useState('');useEffect(()=>{api.get('/auth/me/').then(r=>P(r.data.profile||p))},[]);const save=async e=>{e.preventDefault();try{await api.patch('/auth/me/',p);M('Profile saved.')}catch{M('Could not save profile.')}};return <div className="formpage"><form className="panel" onSubmit={save}><div className="eyebrow">YOUR ACCOUNT</div><h1>Profile settings</h1><label>Phone<input value={p.phone||''} onChange={e=>P({...p,phone:e.target.value})}/></label><label>Community<input value={p.community||''} onChange={e=>P({...p,community:e.target.value})}/></label><label>About you<textarea value={p.bio||''} onChange={e=>P({...p,bio:e.target.value})}/></label><button className="btn full">Save profile</button>{m&&<div className="success">{m}</div>}</form></div>}
function AppRoutes(){const {loading}=useAuth();if(loading)return <div className="center">Loading ShareLoop…</div>;return <Shell><Routes><Route path="/" element={<Home/>}/><Route path="/login" element={<Login/>}/><Route path="/register" element={<Register/>}/><Route path="/resource/:id" element={<Protected><ResourceDetail/></Protected>}/><Route path="/add" element={<Protected><AddResource/></Protected>}/><Route path="/bookings" element={<Protected><Bookings/></Protected>}/><Route path="/mine" element={<Protected><Mine/></Protected>}/><Route path="/tracking/:id" element={<Protected><Tracking/></Protected>}/><Route path="/notifications" element={<Protected><Notifications/></Protected>}/><Route path="/profile" element={<Protected><Profile/></Protected>}/></Routes></Shell>}
export default function App(){return <AuthProvider><AppRoutes/></AuthProvider>}
