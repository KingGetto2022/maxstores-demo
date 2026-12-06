document.addEventListener("DOMContentLoaded", () => {
  const toggle = document.getElementById("menuToggle");
  const sidebar = document.getElementById("sidebar");
  if (toggle && sidebar) toggle.addEventListener("click", () => sidebar.classList.toggle("open"));

  const canvases = [document.getElementById("salesChart"), document.getElementById("productTrend")].filter(Boolean);
  canvases.forEach(canvas => {
  const labels = (canvas.dataset.labels || "").split(",");
  const values = (canvas.dataset.values || "").split(",").map(Number);
  const ctx = canvas.getContext("2d");
  const dpr = window.devicePixelRatio || 1;
  const width = canvas.clientWidth || 600, height = 220;
  canvas.width = width * dpr; canvas.height = height * dpr;
  ctx.scale(dpr, dpr);
  const pad = {l:42, r:12, t:15, b:30}, w=width-pad.l-pad.r, h=height-pad.t-pad.b;
  const max = Math.max(...values, 1) * 1.18;
  ctx.font = "11px Inter, Arial"; ctx.fillStyle = "#8b95a7"; ctx.strokeStyle = "#edf0f4"; ctx.lineWidth=1;
  for(let i=0;i<4;i++){const y=pad.t+h*i/3;ctx.beginPath();ctx.moveTo(pad.l,y);ctx.lineTo(width-pad.r,y);ctx.stroke();ctx.fillText(canvas.id === "productTrend" ? String(Math.round(max*(1-i/3))) : "K"+Math.round(max*(1-i/3)),2,y+4);}
  const pts = values.map((v,i)=>({x:pad.l+(labels.length===1?0:i*w/(labels.length-1)),y:pad.t+h-(v/max*h)}));
  if(pts.length){
    const grad=ctx.createLinearGradient(0,pad.t,0,height);grad.addColorStop(0,"rgba(65,112,245,.20)");grad.addColorStop(1,"rgba(65,112,245,0)");
    ctx.beginPath();pts.forEach((p,i)=>i?ctx.lineTo(p.x,p.y):ctx.moveTo(p.x,p.y));ctx.lineTo(pts[pts.length-1].x,pad.t+h);ctx.lineTo(pts[0].x,pad.t+h);ctx.closePath();ctx.fillStyle=grad;ctx.fill();
    ctx.beginPath();pts.forEach((p,i)=>i?ctx.lineTo(p.x,p.y):ctx.moveTo(p.x,p.y));ctx.strokeStyle="#4774ef";ctx.lineWidth=2.5;ctx.lineJoin="round";ctx.stroke();
    pts.forEach((p,i)=>{ctx.beginPath();ctx.arc(p.x,p.y,3.5,0,Math.PI*2);ctx.fillStyle="#fff";ctx.fill();ctx.strokeStyle="#4774ef";ctx.lineWidth=2;ctx.stroke();ctx.fillStyle="#8b95a7";ctx.font="11px Inter,Arial";ctx.textAlign="center";ctx.fillText(labels[i]||"",p.x,height-8);});
  }
  });
});
