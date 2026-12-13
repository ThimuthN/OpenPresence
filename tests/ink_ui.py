"""Render Ink on SwiftShader, or with --d3d11 on a Windows GPU."""
import argparse
import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright


BUNDLE = Path(__file__).resolve().parents[1] / "web/vendor/vrm.js"


def run(d3d11=False):
    args = ["--use-gl=angle"]
    if d3d11:
        args.extend(["--use-angle=d3d11", "--enable-gpu"])
    else:
        args.extend(["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
    errors, requests = [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or None, args=args)
        page = browser.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        page.on("request", lambda r: requests.append(r.url) if r.url.startswith(("https:", "http:")) else None)
        page.set_content('<div id="mount" style="width:480px;height:440px"></div>')
        result = page.evaluate("""async source=>{
          const url=URL.createObjectURL(new Blob([source],{type:"text/javascript"}));
          const {createInk}=await import(url);
          URL.revokeObjectURL(url);
          const mount=document.getElementById('mount');
          const ink=createInk(mount);
          const canvas=mount.querySelector('canvas'),gl=canvas.getContext('webgl2');
          const renderer=gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL);
          const pixels=new Uint8Array(canvas.width*canvas.height*4);
          let t=performance.now();
          performance.now=()=>t;
          const draw=(state,open,reduced,expression,pose,x=0,y=0)=>{
            t+=70;
            ink.update(state,open,reduced,expression,pose,x,y);
            gl.readPixels(0,0,canvas.width,canvas.height,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
            let hash=2166136261;
            for(const value of pixels)hash=Math.imul(hash^value,16777619)>>>0;
            return hash;
          };
          const rest=draw("idle",0,true,"neutral",null);
          let visible=0,border=0;
          for(let y=0;y<canvas.height;y++)for(let x=0;x<canvas.width;x++){
            if(pixels[4*(x+y*canvas.width)+3]>64){
              visible++;
              if(!x||!y||x===canvas.width-1||y===canvas.height-1)border++;
            }
          }
          const gaze=draw("idle",0,false,"neutral",null,-6,4);
          const poses=["closed","wide","round","teeth","open","closed"].map(
            p=>draw("speaking",.88,true,"neutral",p));
          const listening=draw("recording",0,true,"neutral",null);
          const happy=draw("idle",0,true,"happy",null);
          ink.wave();
          const interrupted=draw("idle",0,true,"neutral",null,6,-4);
          const mouth=canvas.dataset.mouth;
          mount.style.width='272px';
          await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
          const resized=canvas.width;
          const outfits=['ink','ink-01','ink-02','ink-00'].map(code=>{
            ink.configure(code);
            ink.update('idle',0,true);
            const pixels=new Uint8Array(canvas.width*canvas.height*4);
            gl.readPixels(0,0,canvas.width,canvas.height,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
            return pixels.reduce((hash,x)=>Math.imul(hash^x,16777619)>>>0,2166136261);
          });
          if(new Set(outfits).size!==3 || outfits[0]!==outfits[3])throw Error('Incorrect Ink outfit');
          let invalid=false;
          try{ink.configure('ink-10')}catch{invalid=true}
          if(!invalid)throw Error('Accepted an invalid Ink outfit');
          ink.dispose();
          ink.dispose();
          return {renderer,visible,border,rest,gaze,poses,listening,happy,interrupted,mouth,resized};
        }""", BUNDLE.read_text(encoding="utf-8"))
        assert not errors and not requests, (errors, requests)
        assert page.locator("canvas").count() == 0
        browser.close()
    if d3d11:
        assert "Direct3D11" in result["renderer"] and "Microsoft Basic Render" not in result["renderer"], result
    assert result["visible"] > 20000 and result["border"] == 0, result
    assert len({result[key] for key in ("rest", "gaze", "listening", "happy")}) == 4, result
    assert len(set(result["poses"])) == 5, result
    assert result["poses"][0] == result["poses"][-1] == result["rest"] == result["interrupted"], result
    assert result["mouth"] == "0.00" and result["resized"] == 272, result
    print(json.dumps(result))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--d3d11", action="store_true")
    run(parser.parse_args().d3d11)
