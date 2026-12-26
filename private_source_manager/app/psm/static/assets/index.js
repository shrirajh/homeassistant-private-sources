(function(){const e=document.createElement("link").relList;if(e&&e.supports&&e.supports("modulepreload"))return;for(const i of document.querySelectorAll('link[rel="modulepreload"]'))a(i);new MutationObserver(i=>{for(const n of i)if(n.type==="childList")for(const r of n.addedNodes)r.tagName==="LINK"&&r.rel==="modulepreload"&&a(r)}).observe(document,{childList:!0,subtree:!0});function s(i){const n={};return i.integrity&&(n.integrity=i.integrity),i.referrerPolicy&&(n.referrerPolicy=i.referrerPolicy),i.crossOrigin==="use-credentials"?n.credentials="include":i.crossOrigin==="anonymous"?n.credentials="omit":n.credentials="same-origin",n}function a(i){if(i.ep)return;i.ep=!0;const n=s(i);fetch(i.href,n)}})();const Z=globalThis,it=Z.ShadowRoot&&(Z.ShadyCSS===void 0||Z.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,at=Symbol(),ct=new WeakMap;let kt=class{constructor(e,s,a){if(this._$cssResult$=!0,a!==at)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=e,this.t=s}get styleSheet(){let e=this.o;const s=this.t;if(it&&e===void 0){const a=s!==void 0&&s.length===1;a&&(e=ct.get(s)),e===void 0&&((this.o=e=new CSSStyleSheet).replaceSync(this.cssText),a&&ct.set(s,e))}return e}toString(){return this.cssText}};const Pt=t=>new kt(typeof t=="string"?t:t+"",void 0,at),nt=(t,...e)=>{const s=t.length===1?t[0]:e.reduce((a,i,n)=>a+(r=>{if(r._$cssResult$===!0)return r.cssText;if(typeof r=="number")return r;throw Error("Value passed to 'css' function must be a 'css' function result: "+r+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(i)+t[n+1],t[0]);return new kt(s,t,at)},Tt=(t,e)=>{if(it)t.adoptedStyleSheets=e.map(s=>s instanceof CSSStyleSheet?s:s.styleSheet);else for(const s of e){const a=document.createElement("style"),i=Z.litNonce;i!==void 0&&a.setAttribute("nonce",i),a.textContent=s.cssText,t.appendChild(a)}},pt=it?t=>t:t=>t instanceof CSSStyleSheet?(e=>{let s="";for(const a of e.cssRules)s+=a.cssText;return Pt(s)})(t):t;const{is:Ot,defineProperty:Rt,getOwnPropertyDescriptor:Dt,getOwnPropertyNames:Ut,getOwnPropertySymbols:Ht,getPrototypeOf:Nt}=Object,X=globalThis,ht=X.trustedTypes,Mt=ht?ht.emptyScript:"",Lt=X.reactiveElementPolyfillSupport,j=(t,e)=>t,Y={toAttribute(t,e){switch(e){case Boolean:t=t?Mt:null;break;case Object:case Array:t=t==null?t:JSON.stringify(t)}return t},fromAttribute(t,e){let s=t;switch(e){case Boolean:s=t!==null;break;case Number:s=t===null?null:Number(t);break;case Object:case Array:try{s=JSON.parse(t)}catch{s=null}}return s}},rt=(t,e)=>!Ot(t,e),ut={attribute:!0,type:String,converter:Y,reflect:!1,useDefault:!1,hasChanged:rt};Symbol.metadata??=Symbol("metadata"),X.litPropertyMetadata??=new WeakMap;let U=class extends HTMLElement{static addInitializer(e){this._$Ei(),(this.l??=[]).push(e)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(e,s=ut){if(s.state&&(s.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(e)&&((s=Object.create(s)).wrapped=!0),this.elementProperties.set(e,s),!s.noAccessor){const a=Symbol(),i=this.getPropertyDescriptor(e,a,s);i!==void 0&&Rt(this.prototype,e,i)}}static getPropertyDescriptor(e,s,a){const{get:i,set:n}=Dt(this.prototype,e)??{get(){return this[s]},set(r){this[s]=r}};return{get:i,set(r){const u=i?.call(this);n?.call(this,r),this.requestUpdate(e,u,a)},configurable:!0,enumerable:!0}}static getPropertyOptions(e){return this.elementProperties.get(e)??ut}static _$Ei(){if(this.hasOwnProperty(j("elementProperties")))return;const e=Nt(this);e.finalize(),e.l!==void 0&&(this.l=[...e.l]),this.elementProperties=new Map(e.elementProperties)}static finalize(){if(this.hasOwnProperty(j("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(j("properties"))){const s=this.properties,a=[...Ut(s),...Ht(s)];for(const i of a)this.createProperty(i,s[i])}const e=this[Symbol.metadata];if(e!==null){const s=litPropertyMetadata.get(e);if(s!==void 0)for(const[a,i]of s)this.elementProperties.set(a,i)}this._$Eh=new Map;for(const[s,a]of this.elementProperties){const i=this._$Eu(s,a);i!==void 0&&this._$Eh.set(i,s)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(e){const s=[];if(Array.isArray(e)){const a=new Set(e.flat(1/0).reverse());for(const i of a)s.unshift(pt(i))}else e!==void 0&&s.push(pt(e));return s}static _$Eu(e,s){const a=s.attribute;return a===!1?void 0:typeof a=="string"?a:typeof e=="string"?e.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(e=>this.enableUpdating=e),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(e=>e(this))}addController(e){(this._$EO??=new Set).add(e),this.renderRoot!==void 0&&this.isConnected&&e.hostConnected?.()}removeController(e){this._$EO?.delete(e)}_$E_(){const e=new Map,s=this.constructor.elementProperties;for(const a of s.keys())this.hasOwnProperty(a)&&(e.set(a,this[a]),delete this[a]);e.size>0&&(this._$Ep=e)}createRenderRoot(){const e=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return Tt(e,this.constructor.elementStyles),e}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(e=>e.hostConnected?.())}enableUpdating(e){}disconnectedCallback(){this._$EO?.forEach(e=>e.hostDisconnected?.())}attributeChangedCallback(e,s,a){this._$AK(e,a)}_$ET(e,s){const a=this.constructor.elementProperties.get(e),i=this.constructor._$Eu(e,a);if(i!==void 0&&a.reflect===!0){const n=(a.converter?.toAttribute!==void 0?a.converter:Y).toAttribute(s,a.type);this._$Em=e,n==null?this.removeAttribute(i):this.setAttribute(i,n),this._$Em=null}}_$AK(e,s){const a=this.constructor,i=a._$Eh.get(e);if(i!==void 0&&this._$Em!==i){const n=a.getPropertyOptions(i),r=typeof n.converter=="function"?{fromAttribute:n.converter}:n.converter?.fromAttribute!==void 0?n.converter:Y;this._$Em=i;const u=r.fromAttribute(s,n.type);this[i]=u??this._$Ej?.get(i)??u,this._$Em=null}}requestUpdate(e,s,a,i=!1,n){if(e!==void 0){const r=this.constructor;if(i===!1&&(n=this[e]),a??=r.getPropertyOptions(e),!((a.hasChanged??rt)(n,s)||a.useDefault&&a.reflect&&n===this._$Ej?.get(e)&&!this.hasAttribute(r._$Eu(e,a))))return;this.C(e,s,a)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(e,s,{useDefault:a,reflect:i,wrapped:n},r){a&&!(this._$Ej??=new Map).has(e)&&(this._$Ej.set(e,r??s??this[e]),n!==!0||r!==void 0)||(this._$AL.has(e)||(this.hasUpdated||a||(s=void 0),this._$AL.set(e,s)),i===!0&&this._$Em!==e&&(this._$Eq??=new Set).add(e))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(s){Promise.reject(s)}const e=this.scheduleUpdate();return e!=null&&await e,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(const[i,n]of this._$Ep)this[i]=n;this._$Ep=void 0}const a=this.constructor.elementProperties;if(a.size>0)for(const[i,n]of a){const{wrapped:r}=n,u=this[i];r!==!0||this._$AL.has(i)||u===void 0||this.C(i,void 0,n,u)}}let e=!1;const s=this._$AL;try{e=this.shouldUpdate(s),e?(this.willUpdate(s),this._$EO?.forEach(a=>a.hostUpdate?.()),this.update(s)):this._$EM()}catch(a){throw e=!1,this._$EM(),a}e&&this._$AE(s)}willUpdate(e){}_$AE(e){this._$EO?.forEach(s=>s.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(e)),this.updated(e)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(e){return!0}update(e){this._$Eq&&=this._$Eq.forEach(s=>this._$ET(s,this[s])),this._$EM()}updated(e){}firstUpdated(e){}};U.elementStyles=[],U.shadowRootOptions={mode:"open"},U[j("elementProperties")]=new Map,U[j("finalized")]=new Map,Lt?.({ReactiveElement:U}),(X.reactiveElementVersions??=[]).push("2.1.2");const ot=globalThis,mt=t=>t,Q=ot.trustedTypes,bt=Q?Q.createPolicy("lit-html",{createHTML:t=>t}):void 0,At="$lit$",E=`lit$${Math.random().toFixed(9).slice(2)}$`,St="?"+E,It=`<${St}>`,D=document,F=()=>D.createComment(""),q=t=>t===null||typeof t!="object"&&typeof t!="function",lt=Array.isArray,zt=t=>lt(t)||typeof t?.[Symbol.iterator]=="function",et=`[ 	
\f\r]`,z=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,ft=/-->/g,gt=/>/g,T=RegExp(`>|${et}(?:([^\\s"'>=/]+)(${et}*=${et}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),vt=/'/g,$t=/"/g,Et=/^(?:script|style|textarea|title)$/i,jt=t=>(e,...s)=>({_$litType$:t,strings:e,values:s}),o=jt(1),H=Symbol.for("lit-noChange"),l=Symbol.for("lit-nothing"),yt=new WeakMap,R=D.createTreeWalker(D,129);function Ct(t,e){if(!lt(t)||!t.hasOwnProperty("raw"))throw Error("invalid template strings array");return bt!==void 0?bt.createHTML(e):e}const Ft=(t,e)=>{const s=t.length-1,a=[];let i,n=e===2?"<svg>":e===3?"<math>":"",r=z;for(let u=0;u<s;u++){const d=t[u];let b,f,m=-1,x=0;for(;x<d.length&&(r.lastIndex=x,f=r.exec(d),f!==null);)x=r.lastIndex,r===z?f[1]==="!--"?r=ft:f[1]!==void 0?r=gt:f[2]!==void 0?(Et.test(f[2])&&(i=RegExp("</"+f[2],"g")),r=T):f[3]!==void 0&&(r=T):r===T?f[0]===">"?(r=i??z,m=-1):f[1]===void 0?m=-2:(m=r.lastIndex-f[2].length,b=f[1],r=f[3]===void 0?T:f[3]==='"'?$t:vt):r===$t||r===vt?r=T:r===ft||r===gt?r=z:(r=T,i=void 0);const S=r===T&&t[u+1].startsWith("/>")?" ":"";n+=r===z?d+It:m>=0?(a.push(b),d.slice(0,m)+At+d.slice(m)+E+S):d+E+(m===-2?u:S)}return[Ct(t,n+(t[s]||"<?>")+(e===2?"</svg>":e===3?"</math>":"")),a]};class V{constructor({strings:e,_$litType$:s},a){let i;this.parts=[];let n=0,r=0;const u=e.length-1,d=this.parts,[b,f]=Ft(e,s);if(this.el=V.createElement(b,a),R.currentNode=this.el.content,s===2||s===3){const m=this.el.content.firstChild;m.replaceWith(...m.childNodes)}for(;(i=R.nextNode())!==null&&d.length<u;){if(i.nodeType===1){if(i.hasAttributes())for(const m of i.getAttributeNames())if(m.endsWith(At)){const x=f[r++],S=i.getAttribute(m).split(E),J=/([.?@])?(.*)/.exec(x);d.push({type:1,index:n,name:J[2],strings:S,ctor:J[1]==="."?Vt:J[1]==="?"?Bt:J[1]==="@"?Wt:tt}),i.removeAttribute(m)}else m.startsWith(E)&&(d.push({type:6,index:n}),i.removeAttribute(m));if(Et.test(i.tagName)){const m=i.textContent.split(E),x=m.length-1;if(x>0){i.textContent=Q?Q.emptyScript:"";for(let S=0;S<x;S++)i.append(m[S],F()),R.nextNode(),d.push({type:2,index:++n});i.append(m[x],F())}}}else if(i.nodeType===8)if(i.data===St)d.push({type:2,index:n});else{let m=-1;for(;(m=i.data.indexOf(E,m+1))!==-1;)d.push({type:7,index:n}),m+=E.length-1}n++}}static createElement(e,s){const a=D.createElement("template");return a.innerHTML=e,a}}function N(t,e,s=t,a){if(e===H)return e;let i=a!==void 0?s._$Co?.[a]:s._$Cl;const n=q(e)?void 0:e._$litDirective$;return i?.constructor!==n&&(i?._$AO?.(!1),n===void 0?i=void 0:(i=new n(t),i._$AT(t,s,a)),a!==void 0?(s._$Co??=[])[a]=i:s._$Cl=i),i!==void 0&&(e=N(t,i._$AS(t,e.values),i,a)),e}class qt{constructor(e,s){this._$AV=[],this._$AN=void 0,this._$AD=e,this._$AM=s}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(e){const{el:{content:s},parts:a}=this._$AD,i=(e?.creationScope??D).importNode(s,!0);R.currentNode=i;let n=R.nextNode(),r=0,u=0,d=a[0];for(;d!==void 0;){if(r===d.index){let b;d.type===2?b=new B(n,n.nextSibling,this,e):d.type===1?b=new d.ctor(n,d.name,d.strings,this,e):d.type===6&&(b=new Gt(n,this,e)),this._$AV.push(b),d=a[++u]}r!==d?.index&&(n=R.nextNode(),r++)}return R.currentNode=D,i}p(e){let s=0;for(const a of this._$AV)a!==void 0&&(a.strings!==void 0?(a._$AI(e,a,s),s+=a.strings.length-2):a._$AI(e[s])),s++}}class B{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(e,s,a,i){this.type=2,this._$AH=l,this._$AN=void 0,this._$AA=e,this._$AB=s,this._$AM=a,this.options=i,this._$Cv=i?.isConnected??!0}get parentNode(){let e=this._$AA.parentNode;const s=this._$AM;return s!==void 0&&e?.nodeType===11&&(e=s.parentNode),e}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(e,s=this){e=N(this,e,s),q(e)?e===l||e==null||e===""?(this._$AH!==l&&this._$AR(),this._$AH=l):e!==this._$AH&&e!==H&&this._(e):e._$litType$!==void 0?this.$(e):e.nodeType!==void 0?this.T(e):zt(e)?this.k(e):this._(e)}O(e){return this._$AA.parentNode.insertBefore(e,this._$AB)}T(e){this._$AH!==e&&(this._$AR(),this._$AH=this.O(e))}_(e){this._$AH!==l&&q(this._$AH)?this._$AA.nextSibling.data=e:this.T(D.createTextNode(e)),this._$AH=e}$(e){const{values:s,_$litType$:a}=e,i=typeof a=="number"?this._$AC(e):(a.el===void 0&&(a.el=V.createElement(Ct(a.h,a.h[0]),this.options)),a);if(this._$AH?._$AD===i)this._$AH.p(s);else{const n=new qt(i,this),r=n.u(this.options);n.p(s),this.T(r),this._$AH=n}}_$AC(e){let s=yt.get(e.strings);return s===void 0&&yt.set(e.strings,s=new V(e)),s}k(e){lt(this._$AH)||(this._$AH=[],this._$AR());const s=this._$AH;let a,i=0;for(const n of e)i===s.length?s.push(a=new B(this.O(F()),this.O(F()),this,this.options)):a=s[i],a._$AI(n),i++;i<s.length&&(this._$AR(a&&a._$AB.nextSibling,i),s.length=i)}_$AR(e=this._$AA.nextSibling,s){for(this._$AP?.(!1,!0,s);e!==this._$AB;){const a=mt(e).nextSibling;mt(e).remove(),e=a}}setConnected(e){this._$AM===void 0&&(this._$Cv=e,this._$AP?.(e))}}class tt{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(e,s,a,i,n){this.type=1,this._$AH=l,this._$AN=void 0,this.element=e,this.name=s,this._$AM=i,this.options=n,a.length>2||a[0]!==""||a[1]!==""?(this._$AH=Array(a.length-1).fill(new String),this.strings=a):this._$AH=l}_$AI(e,s=this,a,i){const n=this.strings;let r=!1;if(n===void 0)e=N(this,e,s,0),r=!q(e)||e!==this._$AH&&e!==H,r&&(this._$AH=e);else{const u=e;let d,b;for(e=n[0],d=0;d<n.length-1;d++)b=N(this,u[a+d],s,d),b===H&&(b=this._$AH[d]),r||=!q(b)||b!==this._$AH[d],b===l?e=l:e!==l&&(e+=(b??"")+n[d+1]),this._$AH[d]=b}r&&!i&&this.j(e)}j(e){e===l?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,e??"")}}class Vt extends tt{constructor(){super(...arguments),this.type=3}j(e){this.element[this.name]=e===l?void 0:e}}class Bt extends tt{constructor(){super(...arguments),this.type=4}j(e){this.element.toggleAttribute(this.name,!!e&&e!==l)}}class Wt extends tt{constructor(e,s,a,i,n){super(e,s,a,i,n),this.type=5}_$AI(e,s=this){if((e=N(this,e,s,0)??l)===H)return;const a=this._$AH,i=e===l&&a!==l||e.capture!==a.capture||e.once!==a.once||e.passive!==a.passive,n=e!==l&&(a===l||i);i&&this.element.removeEventListener(this.name,this,a),n&&this.element.addEventListener(this.name,this,e),this._$AH=e}handleEvent(e){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,e):this._$AH.handleEvent(e)}}class Gt{constructor(e,s,a){this.element=e,this.type=6,this._$AN=void 0,this._$AM=s,this.options=a}get _$AU(){return this._$AM._$AU}_$AI(e){N(this,e)}}const Kt=ot.litHtmlPolyfillSupport;Kt?.(V,B),(ot.litHtmlVersions??=[]).push("3.3.3");const Jt=(t,e,s)=>{const a=s?.renderBefore??e;let i=a._$litPart$;if(i===void 0){const n=s?.renderBefore??null;a._$litPart$=i=new B(e.insertBefore(F(),n),n,void 0,s??{})}return i._$AI(t),i};const dt=globalThis;class k extends U{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){const e=super.createRenderRoot();return this.renderOptions.renderBefore??=e.firstChild,e}update(e){const s=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(e),this._$Do=Jt(s,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return H}}k._$litElement$=!0,k.finalized=!0,dt.litElementHydrateSupport?.({LitElement:k});const Zt=dt.litElementPolyfillSupport;Zt?.({LitElement:k});(dt.litElementVersions??=[]).push("4.2.2");const W=t=>(e,s)=>{s!==void 0?s.addInitializer(()=>{customElements.define(t,e)}):customElements.define(t,e)};const Yt={attribute:!0,type:String,converter:Y,reflect:!1,hasChanged:rt},Qt=(t=Yt,e,s)=>{const{kind:a,metadata:i}=s;let n=globalThis.litPropertyMetadata.get(i);if(n===void 0&&globalThis.litPropertyMetadata.set(i,n=new Map),a==="setter"&&((t=Object.create(t)).wrapped=!0),n.set(s.name,t),a==="accessor"){const{name:r}=s;return{set(u){const d=e.get.call(this);e.set.call(this,u),this.requestUpdate(r,d,t,!0,u)},init(u){return u!==void 0&&this.C(r,void 0,t,u),u}}}if(a==="setter"){const{name:r}=s;return function(u){const d=this[r];e.call(this,u),this.requestUpdate(r,d,t,!0,u)}}throw Error("Unsupported decorator location: "+a)};function M(t){return(e,s)=>typeof s=="object"?Qt(t,e,s):((a,i,n)=>{const r=i.hasOwnProperty(n);return i.constructor.createProperty(n,a),r?Object.getOwnPropertyDescriptor(i,n):void 0})(t,e,s)}function h(t){return M({...t,state:!0,attribute:!1})}class A extends Error{constructor(e,s,a,i){super(a),this.status=e,this.code=s,this.detail=i,this.name="ApiError"}}async function p(t,e="GET",s){const a=await fetch(t,{method:e,headers:{"Content-Type":"application/json"},body:s===void 0?void 0:JSON.stringify(s)}),i=await a.text();let n={};if(i)try{n=JSON.parse(i)}catch{n={error:i.slice(0,200)}}if(!a.ok)throw new A(a.status,String(n.code??"Error"),String(n.error??a.statusText),n.detail?String(n.detail):void 0);return n}const c={info:()=>p("api/info"),theme:t=>p(`api/theme?dark=${t?1:0}`),vault:{status:()=>p("api/vault"),setPassphrase:t=>p("api/vault/passphrase","POST",{passphrase:t}),change:(t,e)=>p("api/vault/passphrase","PUT",{current:t,new:e}),remove:t=>p("api/vault/passphrase","DELETE",{passphrase:t}),unlock:t=>p("api/vault/unlock","POST",{passphrase:t}),lock:()=>p("api/vault/lock","POST")},credentials:{list:()=>p("api/credentials"),create:t=>p("api/credentials","POST",t),remove:t=>p(`api/credentials/${t}`,"DELETE"),rotate:t=>p(`api/credentials/${t}/rotate`,"POST"),setTier:(t,e)=>p(`api/credentials/${t}/tier`,"PUT",{tier:e}),test:(t,e)=>p(`api/credentials/${t}/test`,"POST",{url:e})},repos:{list:()=>p("api/repos"),add:t=>p("api/repos","POST",t),patch:(t,e)=>p(`api/repos/${t}`,"PATCH",e),remove:(t,e=!1)=>p(`api/repos/${t}?force=${e?1:0}`,"DELETE"),refs:t=>p(`api/repos/${t}/refs`),releases:t=>p(`api/repos/${t}/releases`),refresh:t=>p(`api/repos/${t}/refresh`,"POST"),install:(t,e)=>p(`api/repos/${t}/install`,"POST",{ref:e}),uninstall:(t,e=!1)=>p(`api/repos/${t}/uninstall`,"POST",{force:e}),addException:(t,e,s)=>p(`api/repos/${t}/age-exceptions`,"POST",{sha:e,note:s}),removeException:(t,e)=>p(`api/repos/${t}/age-exceptions/${e}`,"DELETE")},certificates:{list:()=>p("api/certificates"),add:t=>p("api/certificates","POST",{pem:t}),remove:t=>p(`api/certificates/${t}`,"DELETE")},hosts:{scan:(t,e=22)=>p("api/hosts/scan","POST",{host:t,port:e}),trust:t=>p("api/hosts/trust","POST",{lines:t})},updates:{check:()=>p("api/updates/check","POST")},core:{restart:()=>p("api/core/restart","POST")},helper:{status:()=>p("api/helper"),install:()=>p("api/helper/install","POST")}},G=nt`
  :host {
    --psm-bg: var(--primary-background-color, #fafafa);
    --psm-card: var(--card-background-color, #ffffff);
    --psm-fg: var(--primary-text-color, #212121);
    --psm-muted: var(--secondary-text-color, #727272);
    --psm-line: var(--divider-color, rgba(0, 0, 0, 0.12));
    --psm-accent: var(--primary-color, #03a9f4);
    --psm-ok: var(--success-color, #43a047);
    --psm-warn: var(--warning-color, #ffa600);
    --psm-bad: var(--error-color, #db4437);
    --psm-radius: 12px;
  }

  @media (prefers-color-scheme: dark) {
    :host {
      --psm-bg: var(--primary-background-color, #111111);
      --psm-card: var(--card-background-color, #1c1c1c);
      --psm-fg: var(--primary-text-color, #e1e1e1);
      --psm-muted: var(--secondary-text-color, #9b9b9b);
      --psm-line: var(--divider-color, rgba(225, 225, 225, 0.12));
    }
  }
`,K=nt`
  * {
    box-sizing: border-box;
  }

  .card {
    background: var(--psm-card);
    border: 1px solid var(--psm-line);
    border-radius: var(--psm-radius);
    padding: 16px 20px;
    margin-bottom: 12px;
  }

  h2 {
    margin: 0 0 4px;
    font-size: 18px;
    font-weight: 600;
  }

  h3 {
    margin: 0;
    font-size: 15px;
    font-weight: 600;
  }

  p.hint {
    margin: 0 0 16px;
    color: var(--psm-muted);
    font-size: 13px;
  }

  button {
    font: inherit;
    font-size: 13px;
    padding: 7px 14px;
    border-radius: 8px;
    border: 1px solid var(--psm-line);
    background: transparent;
    color: var(--psm-fg);
    cursor: pointer;
    transition: background 120ms ease, border-color 120ms ease;
  }
  button:hover:not(:disabled) {
    border-color: var(--psm-accent);
  }
  button:disabled {
    opacity: 0.45;
    cursor: not-allowed;
  }
  button.primary {
    background: var(--psm-accent);
    border-color: var(--psm-accent);
    color: #fff;
  }
  button.danger {
    color: var(--psm-bad);
    border-color: color-mix(in srgb, var(--psm-bad) 40%, transparent);
  }
  button.danger:hover:not(:disabled) {
    border-color: var(--psm-bad);
  }

  input,
  select,
  textarea {
    font: inherit;
    font-size: 13px;
    width: 100%;
    padding: 8px 10px;
    border-radius: 8px;
    border: 1px solid var(--psm-line);
    background: var(--psm-bg);
    color: var(--psm-fg);
  }
  input:focus,
  select:focus,
  textarea:focus {
    outline: 2px solid color-mix(in srgb, var(--psm-accent) 45%, transparent);
    outline-offset: -1px;
  }
  textarea {
    min-height: 110px;
    font-family: ui-monospace, "Cascadia Code", Consolas, monospace;
    resize: vertical;
  }

  label {
    display: block;
    margin-bottom: 12px;
    font-size: 12px;
    color: var(--psm-muted);
  }
  label > span {
    display: block;
    margin-bottom: 5px;
  }
  label.inline {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 13px;
    color: var(--psm-fg);
  }
  label.inline input {
    width: auto;
  }

  .row {
    display: flex;
    gap: 8px;
    align-items: center;
    flex-wrap: wrap;
  }
  .grow {
    flex: 1;
    min-width: 0;
  }
  .actions {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    margin-top: 12px;
  }
  .grid2 {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 0 16px;
  }

  .pill {
    display: inline-block;
    padding: 2px 9px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.02em;
    white-space: nowrap;
  }
  .pill.ok {
    background: color-mix(in srgb, var(--psm-ok) 18%, transparent);
    color: var(--psm-ok);
  }
  .pill.warn {
    background: color-mix(in srgb, var(--psm-warn) 20%, transparent);
    color: var(--psm-warn);
  }
  .pill.bad {
    background: color-mix(in srgb, var(--psm-bad) 18%, transparent);
    color: var(--psm-bad);
  }
  .pill.plain {
    background: color-mix(in srgb, var(--psm-muted) 16%, transparent);
    color: var(--psm-muted);
  }

  code,
  .mono {
    font-family: ui-monospace, "Cascadia Code", Consolas, monospace;
    font-size: 12px;
    word-break: break-all;
  }

  .banner {
    border-radius: 8px;
    padding: 10px 12px;
    font-size: 13px;
    margin-bottom: 12px;
  }
  .banner.bad {
    background: color-mix(in srgb, var(--psm-bad) 12%, transparent);
    color: var(--psm-bad);
  }
  .banner.ok {
    background: color-mix(in srgb, var(--psm-ok) 12%, transparent);
    color: var(--psm-ok);
  }
  .banner.warn {
    background: color-mix(in srgb, var(--psm-warn) 14%, transparent);
    color: var(--psm-warn);
  }

  .empty {
    text-align: center;
    color: var(--psm-muted);
    padding: 36px 12px;
    font-size: 14px;
  }

  dl {
    display: grid;
    grid-template-columns: max-content 1fr;
    gap: 4px 14px;
    margin: 0;
    font-size: 13px;
  }
  dt {
    color: var(--psm-muted);
  }
  dd {
    margin: 0;
  }

  h4 {
    margin: 18px 0 6px;
    font-size: 14px;
    font-weight: 600;
  }
  button.small {
    padding: 2px 9px;
    font-size: 12px;
  }
  .scroll {
    max-height: 280px;
    overflow: auto;
  }
  table.list {
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
  }
  table.list th {
    text-align: left;
    font-weight: 600;
    color: var(--psm-muted);
    padding: 4px 10px 4px 0;
    border-bottom: 1px solid var(--psm-line);
  }
  table.list td {
    padding: 5px 10px 5px 0;
    border-bottom: 1px solid var(--psm-line);
    vertical-align: middle;
  }
`;var Xt=Object.defineProperty,te=Object.getOwnPropertyDescriptor,_=(t,e,s,a)=>{for(var i=a>1?void 0:a?te(e,s):e,n=t.length-1,r;n>=0;n--)(r=t[n])&&(i=(a?r(e,s,i):r(i))||i);return a&&i&&Xt(e,s,i),i};let v=class extends k{constructor(){super(...arguments),this.items=[],this.busy=!1,this.error="",this.notice="",this.adding=!1,this.kind="ssh",this.importing=!1,this.copied=""}connectedCallback(){super.connectedCallback(),this.load()}async load(){try{this.items=await c.credentials.list()}catch(t){this.error=t instanceof A?t.message:String(t)}}render(){return o`
      ${this.error?o`<div class="banner bad">${this.error}</div>`:l}
      ${this.notice?o`<div class="banner ok">${this.notice}</div>`:l}

      <div class="card">
        <div class="row">
          <div class="grow">
            <h2>Credentials</h2>
            <p class="hint" style="margin:0">
              One credential per repository keeps the blast radius of a leak to a single repository.
            </p>
          </div>
          <button class="primary" @click=${()=>this.adding=!this.adding}>
            ${this.adding?"Cancel":"Add credential"}
          </button>
        </div>
      </div>

      ${this.adding?this.renderForm():l}
      ${this.items.length===0&&!this.adding?o`<div class="card"><div class="empty">No credentials yet.</div></div>`:this.items.map(t=>this.renderCredential(t))}
    `}renderForm(){return o`
      <div class="card">
        <h3>New credential</h3>
        <div class="actions" style="margin:12px 0">
          <button class=${this.kind==="ssh"?"primary":""} @click=${()=>this.kind="ssh"}>
            SSH deploy key
          </button>
          <button
            class=${this.kind==="token"?"primary":""}
            @click=${()=>this.kind="token"}
          >
            Access token
          </button>
        </div>

        <form @submit=${this.onCreate}>
          <div class="grid2">
            <label>
              <span>Label</span>
              <input name="label" required placeholder="my-private-card" />
            </label>
            <label>
              <span>Tier</span>
              <select name="tier">
                <option value="unattended">unattended, updates without you</option>
                <option value="protected" ?disabled=${!this.status.passphrase_set}>
                  protected, needs the passphrase
                </option>
              </select>
            </label>
          </div>

          ${this.kind==="ssh"?this.renderSshFields():this.renderTokenFields()}

          <div class="actions">
            <button class="primary" ?disabled=${this.busy} type="submit">
              ${this.busy?"Working…":this.kind==="ssh"&&!this.importing?"Generate key":"Save"}
            </button>
          </div>
        </form>
      </div>
    `}renderSshFields(){return o`
      <label class="inline" style="margin-bottom:12px">
        <input
          type="checkbox"
          .checked=${this.importing}
          @change=${t=>this.importing=t.target.checked}
        />
        Paste an existing private key instead of generating one
      </label>
      ${this.importing?o`<label>
            <span>Private key, unencrypted OpenSSH or PEM</span>
            <textarea name="private_key" required placeholder="-----BEGIN OPENSSH PRIVATE KEY-----"></textarea>
          </label>`:o`<p class="hint">
            A fresh Ed25519 key is generated. Copy the public half into the repository's deploy keys.
          </p>`}
    `}renderTokenFields(){return o`
      <div class="grid2">
        <label>
          <span>Token</span>
          <input name="token" type="password" required placeholder="github_pat_… or glpat-…" />
        </label>
        <label>
          <span>Username, optional</span>
          <input name="username" placeholder="x-access-token" />
        </label>
      </div>
    `}renderCredential(t){const e=t.tier==="protected"&&!this.status.unlocked;return o`
      <div class="card">
        <div class="row">
          <h3 class="grow">${t.label}</h3>
          <span class="pill plain">${t.kind}</span>
          <span class="pill ${t.tier==="protected"?"warn":"plain"}">${t.tier}</span>
          ${e?o`<span class="pill bad">locked</span>`:l}
        </div>

        <dl style="margin-top:10px">
          ${t.fingerprint?o`<dt>Fingerprint</dt>
                <dd class="mono">${t.fingerprint}</dd>`:l}
          ${t.username?o`<dt>Username</dt><dd>${t.username}</dd>`:l}
          <dt>Used by</dt>
          <dd>${t.repo_count} ${t.repo_count===1?"repository":"repositories"}</dd>
        </dl>

        ${t.public_key?o`
              <label style="margin-top:12px">
                <span>Public key, paste this into the deploy keys of the repository</span>
                <textarea readonly style="min-height:72px">${t.public_key}</textarea>
              </label>
              <button @click=${()=>this.copy(t)}>
                ${this.copied===t.id?"Copied":"Copy public key"}
              </button>
            `:l}

        <div class="actions">
          ${t.kind==="ssh"?o`<button ?disabled=${this.busy||e} @click=${()=>this.rotate(t)}>
                Rotate key
              </button>`:l}
          <button
            ?disabled=${this.busy||!this.status.passphrase_set||!this.status.unlocked}
            @click=${()=>this.move(t)}
            title=${this.status.passphrase_set?"":"Set a passphrase first"}
          >
            Move to ${t.tier==="protected"?"unattended":"protected"}
          </button>
          <button class="danger" ?disabled=${this.busy||t.repo_count>0} @click=${()=>this.deleteCredential(t)}>
            Delete
          </button>
        </div>
      </div>
    `}async copy(t){try{await navigator.clipboard.writeText(t.public_key??""),this.copied=t.id,setTimeout(()=>this.copied="",2e3)}catch{this.error="Clipboard access was refused, select the text manually"}}async act(t,e){this.busy=!0,this.error="",this.notice="";try{await t(),this.notice=e,await this.load(),this.dispatchEvent(new CustomEvent("credentials-changed",{bubbles:!0,composed:!0}))}catch(s){this.error=s instanceof A?s.message:String(s)}finally{this.busy=!1}}onCreate(t){t.preventDefault();const e=new FormData(t.target),s={kind:this.kind,label:String(e.get("label")??""),tier:String(e.get("tier")??"unattended")};if(this.kind==="ssh"&&this.importing&&(s.private_key=String(e.get("private_key")??"")),this.kind==="token"){s.token=String(e.get("token")??"");const a=String(e.get("username")??"").trim();a&&(s.username=a)}this.act(async()=>{await c.credentials.create(s),this.adding=!1},"Credential created")}rotate(t){this.act(()=>c.credentials.rotate(t.id),"New key generated, update the deploy key")}move(t){const e=t.tier==="protected"?"unattended":"protected";this.act(()=>c.credentials.setTier(t.id,e),`Moved to the ${e} tier`)}deleteCredential(t){this.act(()=>c.credentials.remove(t.id),"Credential deleted")}};v.styles=[G,K];_([M({attribute:!1})],v.prototype,"status",2);_([h()],v.prototype,"items",2);_([h()],v.prototype,"busy",2);_([h()],v.prototype,"error",2);_([h()],v.prototype,"notice",2);_([h()],v.prototype,"adding",2);_([h()],v.prototype,"kind",2);_([h()],v.prototype,"importing",2);_([h()],v.prototype,"copied",2);v=_([W("psm-credentials-view")],v);var ee=Object.defineProperty,se=Object.getOwnPropertyDescriptor,y=(t,e,s,a)=>{for(var i=a>1?void 0:a?se(e,s):e,n=t.length-1,r;n>=0;n--)(r=t[n])&&(i=(a?r(e,s,i):r(i))||i);return a&&i&&ee(e,s,i),i};const ie=[["","detect automatically"],["integration","integration"],["plugin","Lovelace card"],["theme","theme"],["python_script","python script"],["appdaemon","AppDaemon app"],["addon","Home Assistant add-on"]],_t=7;function ae(t){return t.ref_kind==="branch"?`rolling, branch ${t.pinned_ref??"default"}`:t.pinned?`pinned to ${t.pinned_label??t.pinned_ref}`:"newest tag"}function O(t){if(!t)return"unknown";const e=new Date(t);return Number.isNaN(e.getTime())?t:e.toLocaleString(void 0,{dateStyle:"medium",timeStyle:"short"})}function ne(t){return t==null?"not seen":t<1/24?"under an hour":t<2?`${Math.floor(t*24)} hours`:`${t.toFixed(1)} days`}function wt(t,e){return!!t.min_age_days&&e.eligible===!1&&!e.exempt}function xt(t){const e=(t.replace(/^[vV]+/,"").match(/\d+/g)??[]).slice(0,4).map(Number);for(;e.length<4;)e.push(0);const s=/[-+._](alpha|beta|rc|dev|pre|snapshot)/i.test(t)?0:1;return[/^[vV]?\d/.test(t)?1:0,...e,s]}function st(t,e){if(t.kind!==e.kind)return t.kind==="tag"?-1:1;if(t.kind==="tag"){const s=xt(t.name),a=xt(e.name);for(let i=0;i<s.length;i++)if(s[i]!==a[i])return a[i]-s[i];return e.name.localeCompare(t.name)}return(e.since??e.first_seen??"").localeCompare(t.since??t.first_seen??"")}let g=class extends k{constructor(){super(...arguments),this.credentials=[],this.items=[],this.busy="",this.error="",this.notice="",this.adding=!1,this.expanded="",this.refs={},this.exceptionDraft={}}connectedCallback(){super.connectedCallback(),this.load()}async load(){try{this.items=await c.repos.list()}catch(t){this.error=t instanceof A?t.message:String(t)}}render(){const t=this.items.filter(e=>e.update_available).length;return o`
      ${this.error?o`<div class="banner bad">${this.error}</div>`:l}
      ${this.notice?o`<div class="banner ok">${this.notice}</div>`:l}

      <div class="card">
        <div class="row">
          <div class="grow">
            <h2>Repositories</h2>
            <p class="hint" style="margin:0">
              ${this.items.length} tracked${t?`, ${t} with updates available`:""}
            </p>
          </div>
          <button ?disabled=${this.busy!==""} @click=${this.checkAll}>Check for updates</button>
          <button class="primary" @click=${()=>this.adding=!this.adding}>
            ${this.adding?"Cancel":"Add repository"}
          </button>
        </div>
      </div>

      ${this.adding?this.renderAdd():l}
      ${this.items.length===0&&!this.adding?o`<div class="card"><div class="empty">Nothing tracked yet.</div></div>`:this.items.map(e=>this.renderRepo(e))}
    `}renderAdd(){return o`
      <div class="card">
        <h3>Add repository</h3>
        <p class="hint">
          Any git URL. Use an ssh URL with a deploy key, or an https URL with a token.
        </p>
        <form @submit=${this.onAdd}>
          <label>
            <span>Repository URL</span>
            <input name="url" required placeholder="git@github.com:me/my-private-card.git" />
          </label>
          <div class="grid2">
            <label>
              <span>Credential</span>
              <select name="credential_id">
                <option value="">none, public repository</option>
                ${this.credentials.map(t=>o`<option value=${t.id}>${t.label} (${t.kind}, ${t.tier})</option>`)}
              </select>
            </label>
            <label>
              <span>Category</span>
              <select name="category">
                ${ie.map(([t,e])=>o`<option value=${t}>${e}</option>`)}
              </select>
            </label>
            <label>
              <span>Release channel</span>
              <select name="ref_kind">
                <option value="tag">newest tag</option>
                <option value="branch">rolling, follow a branch</option>
              </select>
            </label>
            <label>
              <span>Branch or tag, optional</span>
              <input name="pinned_ref" placeholder="leave empty for newest tag or default branch" />
            </label>
          </div>
          <label class="inline" style="margin-bottom:12px">
            <input type="checkbox" name="auto_update" />
            Install updates automatically
          </label>
          <div class="actions">
            <button class="primary" ?disabled=${this.busy!==""} type="submit">
              ${this.busy==="add"?"Cloning…":"Add"}
            </button>
          </div>
        </form>
      </div>
    `}renderRepo(t){const e=this.expanded===t.id,s=this.busy===t.id;return o`
      <div class="card">
        <div class="row">
          <div class="grow">
            <h3>${t.slug}</h3>
              <div class="hint" style="margin:2px 0 0">
              ${t.host} · ${t.category}
              ${t.ref_kind==="branch"?o`· <span class="pill plain">rolling</span>`:l}
              ${t.pinned?o`· <span class="pill plain">pinned</span>`:l}
              ${t.min_age_days?o`· <span class="pill plain">${t.min_age_days}-day minimum age</span>`:l}
            </div>
          </div>
          ${t.update_available?o`<span class="pill warn">
                ${t.pinned?`${t.available_version} available, pinned`:`update ${t.available_version}`}
              </span>`:l}
          <span class="pill ${t.installed?"ok":"plain"}">
            ${t.installed?t.installed_version??"installed":"not installed"}
          </span>
        </div>

        ${t.held_back?o`<p class="hint" style="margin:8px 0 0">
              ${t.held_back.version} is held back by the minimum release age until
              ${O(t.held_back.eligible_at)}.
            </p>`:l}
        ${t.last_error?o`<div class="banner bad" style="margin-top:10px">${t.last_error}</div>`:l}

        <div class="actions">
          <button
            class=${t.update_available&&!t.pinned||!t.installed?"primary":""}
            ?disabled=${s}
            title=${t.pinned?`Installs the pin, ${t.pinned_label??t.pinned_ref}`:""}
            @click=${()=>this.install(t)}
          >
            ${s?"Working…":t.installed?t.pinned?"Reinstall pin":"Update":"Install"}
          </button>
          <button ?disabled=${s} @click=${()=>this.refresh(t)}>Check</button>
          <button ?disabled=${s} @click=${()=>this.toggle(t)}>
            ${e?"Hide":"Details"}
          </button>
          ${t.installed?o`<button ?disabled=${s} @click=${()=>this.uninstall(t)}>Uninstall</button>`:l}
          <button class="danger" ?disabled=${s} @click=${()=>this.deleteRepo(t)}>Remove</button>
        </div>

        ${e?this.renderDetails(t):l}
      </div>
    `}renderDetails(t){const e=this.refs[t.id]??[],s=e.filter(i=>i.kind==="branch"),a=t.ref_kind==="branch";return o`
      <div style="margin-top:16px; border-top:1px solid var(--psm-line); padding-top:14px">
        <dl>
          <dt>URL</dt><dd class="mono">${t.url}</dd>
          <dt>Tracking</dt><dd>${ae(t)}</dd>
          <dt>Installed ref</dt><dd class="mono">${t.installed_ref?.slice(0,12)??"none"}</dd>
          <dt>Last checked</dt><dd>${t.last_checked??"never"}</dd>
        </dl>

        <h4>Source</h4>
        <div class="grid2">
          <label>
            <span>Credential</span>
            <select @change=${i=>this.patch(t,{credential_id:i.target.value})}>
              <option value="" ?selected=${!t.credential_id}>none</option>
              ${this.credentials.map(i=>o`<option value=${i.id} ?selected=${i.id===t.credential_id}>
                  ${i.label}
                </option>`)}
            </select>
          </label>

          <label>
            <span>Release channel</span>
            <select
              @change=${i=>this.patch(t,{ref_kind:i.target.value,clear_pin:!0})}
            >
              <option value="tag" ?selected=${!a}>newest tag</option>
              <option value="branch" ?selected=${a}>rolling, follow a branch</option>
            </select>
          </label>
        </div>

        <h4>Version</h4>
        <div class="grid2">
          ${a?o`<label>
                <span>Branch to follow</span>
                <select
                  @change=${i=>this.patch(t,{pinned_ref:i.target.value})}
                >
                  <option value="">default branch</option>
                  ${s.map(i=>o`<option value=${i.name} ?selected=${i.name===t.pinned_ref}>
                      ${i.name}
                    </option>`)}
                </select>
              </label>`:o`<label>
                <span>Pin to a tag</span>
                <select
                  @change=${i=>{const n=i.target.value;this.patch(t,n?{pinned_ref:n}:{clear_pin:!0})}}
                >
                  <option value="" ?selected=${!t.pinned_ref}>track the newest</option>
                  ${t.pinned_ref&&!e.some(i=>i.kind==="tag"&&i.name===t.pinned_ref)?o`<option value=${t.pinned_ref} selected>
                        ${t.pinned_label??t.pinned_ref}
                      </option>`:l}
                  ${[...e].filter(i=>i.kind==="tag").sort(st).map(i=>o`<option value=${i.name} ?selected=${i.name===t.pinned_ref}>
                        ${i.name}${wt(t,i)?` (held until ${O(i.eligible_at)})`:""}
                      </option>`)}
                </select>
              </label>`}

          <label>
            <span>Install a specific ref now</span>
            <select @change=${i=>this.install(t,i.target.value)}>
              <option value="">choose a ref…</option>
              ${[...e].sort(st).map(i=>o`<option value=${i.name}>
                  ${i.name} (${i.kind}${wt(t,i)?`, held until ${O(i.eligible_at)}`:""})
                </option>`)}
            </select>
          </label>
        </div>

        ${a?o`<p class="hint" style="margin:0">
              A rolling repository updates whenever the branch moves, so the version shown is
              the branch and its head commit.
            </p>`:o`<form @submit=${i=>this.pinCommit(i,t)}>
              <label>
                <span>Or pin an exact commit</span>
                <div class="row" style="flex-wrap:nowrap">
                  <input class="grow mono" name="sha" placeholder="commit hash" autocomplete="off" />
                  <button type="submit" ?disabled=${this.busy!==""}>Pin</button>
                </div>
              </label>
            </form>`}
        ${t.pinned?o`<p class="hint" style="margin:0">
              Pinned to ${t.pinned_label??t.pinned_ref}. Automatic updates leave a pin
              alone; newer releases are still reported. Choose "track the newest" to move on.
            </p>`:l}

        <h4>Updates</h4>
        <label class="inline">
          <input
            type="checkbox"
            .checked=${t.auto_update}
            @change=${i=>this.patch(t,{auto_update:i.target.checked})}
          />
          Install updates automatically${t.pinned?" (not while pinned)":""}
        </label>
        ${t.category==="integration"?o`<label class="inline">
              <input
                type="checkbox"
                .checked=${t.hot_reload}
                @change=${i=>this.patch(t,{hot_reload:i.target.checked})}
              />
              Apply updates without restarting Home Assistant, if the repository supports it
            </label>`:l}

        ${this.renderMinAge(t)} ${this.renderRefs(t,e)}
      </div>
    `}renderMinAge(t){const e=!!t.min_age_days;return o`
      <h4>Minimum release age</h4>
      <label class="inline">
        <input
          type="checkbox"
          .checked=${e}
          @change=${s=>this.patch(t,{min_age_days:s.target.checked?_t:null})}
        />
        Only install releases public for at least
        <input
          type="number"
          min="1"
          max="3650"
          style="width:5em; padding:4px 8px"
          .value=${String(t.min_age_days??_t)}
          ?disabled=${!e}
          @change=${s=>{const a=Number.parseInt(s.target.value,10);a>0&&this.patch(t,{min_age_days:a})}}
        />
        days
      </label>
      <p class="hint" style="margin:0">
        A compromised release is usually caught within days. Age counts from the host's release
        date, or from when this add-on first saw the commit, never from dates inside git, which
        anyone can write. Moving a tag starts its clock again. Applies to every install,
        including pins and refs installed by hand.
      </p>
      ${e||t.age_exceptions.length?this.renderExceptions(t):l}
    `}renderExceptions(t){return o`
      <h4>Exceptions</h4>
      ${t.age_exceptions.length?o`<div class="scroll"><table class="list">
            <tr><th>Commit</th><th>Note</th><th>Added</th><th></th></tr>
            ${t.age_exceptions.map(e=>o`<tr>
                <td class="mono" title=${e.sha}>${e.sha.slice(0,12)}</td>
                <td>${e.note??""}</td>
                <td>${O(e.added_at)}</td>
                <td style="text-align:right">
                  <button class="small" @click=${()=>this.removeException(t,e.sha)}>
                    Remove
                  </button>
                </td>
              </tr>`)}
          </table></div>`:o`<p class="hint" style="margin:0 0 6px">
            None. An exception lets one exact commit in early, for an urgent fix.
          </p>`}
      <form class="row" style="margin-top:8px" @submit=${e=>this.addException(e,t)}>
        <input
          class="grow mono"
          name="sha"
          placeholder="full 40 character commit hash"
          autocomplete="off"
          .value=${this.exceptionDraft[t.id]??""}
        />
        <input class="grow" name="note" placeholder="why, e.g. urgent security fix" />
        <button type="submit" ?disabled=${this.busy!==""}>Add exception</button>
      </form>
    `}renderRefs(t,e){if(!e.length)return l;const s=!!t.min_age_days;return o`
      <h4>Branches and tags</h4>
      <div class="scroll">
        <table class="list">
          <tr>
            <th>Ref</th><th>Commit</th><th>Public for</th>${s?o`<th>Minimum age</th>`:l}
          </tr>
          ${[...e].sort(st).map(a=>o`<tr>
              <td>${a.name} <span class="hint">${a.kind}</span></td>
              <td class="mono" style="white-space:nowrap" title=${a.sha}>${a.sha.slice(0,7)}</td>
              <td
                title=${a.source==="release"?`released ${O(a.published_at)}`:`first seen ${O(a.first_seen)}`}
              >
                ${ne(a.age_days)}${a.source==="release"?" (release)":""}
              </td>
              ${s?o`<td>
                    ${a.exempt?o`<span class="pill ok">exception</span>`:a.eligible?o`<span class="pill ok">old enough</span>`:o`<div class="row" style="gap:6px">
                            <span class="pill warn">until ${O(a.eligible_at)}</span>
                            <button
                              class="small"
                              title="Fill in the exception form with this commit"
                              @click=${()=>this.exceptionDraft={...this.exceptionDraft,[t.id]:a.sha}}
                            >
                              Allow early…
                            </button>
                          </div>`}
                  </td>`:l}
            </tr>`)}
        </table>
      </div>
    `}async act(t,e,s){this.busy=t,this.error="",this.notice="";try{const a=await e();this.notice=typeof s=="function"?s(a):s,await this.load(),this.expanded&&await this.loadRefs(this.expanded)}catch(a){this.error=a instanceof A?`${a.message}${a.detail?` — ${a.detail}`:""}`:String(a)}finally{this.busy=""}}onAdd(t){t.preventDefault();const e=new FormData(t.target),s={url:String(e.get("url")??"").trim(),credential_id:String(e.get("credential_id")??"")||null,category:String(e.get("category")??"")||null,ref_kind:String(e.get("ref_kind")??"tag"),pinned_ref:String(e.get("pinned_ref")??"").trim()||null,auto_update:e.get("auto_update")==="on"};this.act("add",async()=>{await c.repos.add(s),this.adding=!1},"Repository added")}install(t,e){e!==""&&this.act(t.id,()=>c.repos.install(t.id,e),s=>s.reloaded?`Installed ${t.slug} and loaded it, no restart needed`:t.category!=="integration"?`Installed ${t.slug}`:`Installed ${t.slug}. ${s.reload_note??"Restart Home Assistant to load it."}`)}refresh(t){this.act(t.id,()=>c.repos.refresh(t.id),`Checked ${t.slug}`)}uninstall(t){this.act(t.id,async()=>{const e=await c.repos.uninstall(t.id);if(e.modified.length)throw new A(409,"Modified",`Locally modified files were left alone: ${e.modified.join(", ")}`)},`Uninstalled ${t.slug}`)}deleteRepo(t){this.act(t.id,()=>c.repos.remove(t.id),`Removed ${t.slug}`)}patch(t,e){this.act(t.id,()=>c.repos.patch(t.id,e),"Saved")}pinCommit(t,e){t.preventDefault();const s=t.target,a=String(new FormData(s).get("sha")??"").trim();a&&this.act(e.id,async()=>{const i=await c.repos.patch(e.id,{pinned_ref:a});return s.reset(),i},i=>`Pinned ${e.slug} to ${i.pinned_label??i.pinned_ref}`)}addException(t,e){t.preventDefault();const s=t.target,a=new FormData(s),i=String(a.get("sha")??"").trim(),n=String(a.get("note")??"").trim();i&&this.act(e.id,async()=>{await c.repos.addException(e.id,i,n),s.reset();const{[e.id]:r,...u}=this.exceptionDraft;this.exceptionDraft=u},`Exception added: ${i.slice(0,12)} can be installed now`)}removeException(t,e){this.act(t.id,()=>c.repos.removeException(t.id,e),`Exception for ${e.slice(0,12)} removed`)}async loadRefs(t){try{this.refs={...this.refs,[t]:await c.repos.refs(t)}}catch{this.refs={...this.refs,[t]:[]}}}async toggle(t){if(this.expanded===t.id){this.expanded="";return}this.expanded=t.id,this.refs[t.id]||await this.loadRefs(t.id)}checkAll(){this.act("all",async()=>{const t=await c.updates.check(),e=t.held_back?.length??0;this.notice=`Checked ${t.checked}, ${t.updates.length} with updates${e?`, ${e} held back by minimum age`:""}${t.skipped_locked?`, ${t.skipped_locked} skipped while locked`:""}`},"")}};g.styles=[G,K];y([M({attribute:!1})],g.prototype,"status",2);y([M({attribute:!1})],g.prototype,"credentials",2);y([h()],g.prototype,"items",2);y([h()],g.prototype,"busy",2);y([h()],g.prototype,"error",2);y([h()],g.prototype,"notice",2);y([h()],g.prototype,"adding",2);y([h()],g.prototype,"expanded",2);y([h()],g.prototype,"refs",2);y([h()],g.prototype,"exceptionDraft",2);g=y([W("psm-repos-view")],g);var re=Object.defineProperty,oe=Object.getOwnPropertyDescriptor,w=(t,e,s,a)=>{for(var i=a>1?void 0:a?oe(e,s):e,n=t.length-1,r;n>=0;n--)(r=t[n])&&(i=(a?r(e,s,i):r(i))||i);return a&&i&&re(e,s,i),i};let $=class extends k{constructor(){super(...arguments),this.busy=!1,this.error="",this.notice="",this.scanned=[],this.scannedHost="",this.removing=""}connectedCallback(){super.connectedCallback(),this.loadHelper(),this.loadCertificates()}async loadCertificates(){try{this.certificates=await c.certificates.list()}catch{this.certificates=void 0}}async loadHelper(){try{this.helper=await c.helper.status()}catch{this.helper=void 0}}render(){return o`
      ${this.error?o`<div class="banner bad">${this.error}</div>`:l}
      ${this.notice?o`<div class="banner ok">${this.notice}</div>`:l}

      <div class="card">
        <h2>Trust a git host</h2>
        <p class="hint">
          GitHub and GitLab are trusted out of the box. Any other ssh host has to be confirmed
          once. Check the fingerprint against what the server operator publishes before accepting.
        </p>
        <form @submit=${this.onScan}>
          <div class="grid2">
            <label><span>Host</span><input name="host" required placeholder="gitea.lan" /></label>
            <label><span>Port</span><input name="port" type="number" value="22" /></label>
          </div>
          <div class="actions">
            <button class="primary" ?disabled=${this.busy} type="submit">Scan</button>
          </div>
        </form>

        ${this.scanned.length?o`
              <div style="margin-top:16px">
                <h3>${this.scannedHost} offered these keys</h3>
                <dl style="margin-top:10px">
                  ${this.scanned.map(t=>o`<dt>${t.type}</dt>
                      <dd class="mono">${t.fingerprint}</dd>`)}
                </dl>
                <div class="actions">
                  <button class="primary" ?disabled=${this.busy} @click=${this.onTrust}>
                    Trust these keys
                  </button>
                  <button @click=${()=>this.scanned=[]}>Discard</button>
                </div>
              </div>
            `:l}
      </div>

      <div class="card">
        <h2>Trusted certificates</h2>
        <p class="hint">
          For servers of your own whose certificates come from an authority of your own. Home
          Assistant trusts it at once, and at every start, also after an update. Whoever holds the
          key of an authority can pass for any server, so add only one you know.
        </p>
        ${this.certificates?.map(t=>this.certificate(t))}
        <form @submit=${this.onCertificate}>
          <label>
            <span>Certificate of the authority (PEM)</span>
            <textarea
              name="pem"
              rows="5"
              required
              spellcheck="false"
              placeholder="-----BEGIN CERTIFICATE-----"
            ></textarea>
          </label>
          <div class="actions">
            <button class="primary" ?disabled=${this.busy} type="submit">Trust it</button>
          </div>
        </form>
      </div>

      <div class="card">
        <h2>Home Assistant</h2>
        <p class="hint">
          Newly installed integrations only load after a restart. Lovelace cards and themes do not
          need one.
        </p>
        <div class="actions">
          <button
            class="danger"
            ?disabled=${this.busy||!this.info?.supervisor}
            @click=${this.onRestart}
          >
            Restart Home Assistant
          </button>
        </div>
        ${this.info?.supervisor?l:o`<div class="banner warn" style="margin-top:12px">
              No Supervisor connection, so Core actions are unavailable. This is expected when
              running outside Home Assistant.
            </div>`}
      </div>

      <div class="card">
        <h2>Restart-free updates</h2>
        <p class="hint">
          A small helper integration lets integrations that support it (their repository has a
          <code>psm.json</code> with <code>"hot_reload": true</code>) load updates without restarting
          Home Assistant. Installing the helper itself needs one restart.
        </p>
        <p>${this.helperText()}</p>
        <div class="actions">
          ${this.helper?.state==="not_installed"||this.helper?.state==="outdated"?o`<button
                class="primary"
                ?disabled=${this.busy||!this.info?.supervisor}
                @click=${this.onInstallHelper}
              >
                ${this.helper?.state==="outdated"?"Update the helper":"Install the helper"}
              </button>`:l}
          <button ?disabled=${this.busy} @click=${()=>{this.loadHelper()}}>Check again</button>
        </div>
      </div>

      <div class="card">
        <h2>About</h2>
        <dl style="margin-top:10px">
          <dt>Version</dt>
          <dd>${this.info?.version??"unknown"}</dd>
          <dt>Supervisor</dt>
          <dd>${this.info?.supervisor?"connected":"not available"}</dd>
          ${this.info?.dev_mode?o`<dt>Mode</dt><dd>development</dd>`:l}
        </dl>
      </div>
    `}certificate(t){const e=new Date(t.not_after),s=e.getTime()-Date.now()<60*864e5;return o`
      <div style="margin:14px 0">
        <h3>${t.title}</h3>
        <dl style="margin-top:8px">
          <dt>Fingerprint</dt>
          <dd class="mono" style="overflow-wrap:anywhere">${t.fingerprint}</dd>
          <dt>Valid until</dt>
          <dd>${e.toLocaleDateString()}${s?" (soon)":l}</dd>
          <dt>Home Assistant</dt>
          <dd>
            ${t.trusted===null?"will trust it once the helper is up to date and has started":t.trusted?"trusts it":"does not trust it, see its log"}
          </dd>
        </dl>
        <div class="actions">
          ${this.removing===t.fingerprint?o`<button
                  class="danger"
                  ?disabled=${this.busy}
                  @click=${()=>this.onRemoveCertificate(t)}
                >
                  Remove ${t.title}
                </button>
                <button @click=${()=>this.removing=""}>Keep it</button>`:o`<button ?disabled=${this.busy} @click=${()=>this.removing=t.fingerprint}>
                Remove
              </button>`}
        </div>
      </div>
    `}onCertificate(t){t.preventDefault();const e=t.target,s=String(new FormData(e).get("pem")??"");this.run(async()=>{const a=new Set(this.certificates?.map(n=>n.fingerprint));this.certificates=await c.certificates.add(s);const i=this.certificates.filter(n=>!a.has(n.fingerprint));this.notice=i.length?`Added ${i.map(n=>n.title).join(", ")}`:"That one was here already",e.reset()})}onRemoveCertificate(t){this.run(async()=>{this.certificates=await c.certificates.remove(t.fingerprint),this.removing="",this.notice=`Removed ${t.title}. Home Assistant stops trusting it at its next start.`})}async run(t){this.busy=!0,this.error="",this.notice="";try{await t()}catch(e){this.error=e instanceof A?e.message:String(e)}finally{this.busy=!1}}onScan(t){t.preventDefault();const e=new FormData(t.target),s=String(e.get("host")??"").trim(),a=Number(e.get("port")??22);this.run(async()=>{const i=await c.hosts.scan(s,a);this.scanned=i.keys,this.scannedHost=`${i.host}:${i.port}`})}onTrust(){this.run(async()=>{const t=await c.hosts.trust(this.scanned.map(e=>e.line));this.notice=`Added ${t.added} host ${t.added===1?"key":"keys"}`,this.scanned=[]})}helperText(){const t=this.helper;if(!t)return"Checking…";switch(t.state){case"active":return`Active (helper ${t.running_version}).`;case"restart_needed":return"Installed. Restart Home Assistant once to start it.";case"outdated":return`Active (helper ${t.running_version}); version ${t.bundled_version} is available.`;default:return"Not installed: integration updates need a restart."}}onInstallHelper(){this.run(async()=>{this.helper=await c.helper.install(),this.notice="Helper installed. Restart Home Assistant once to start it."})}onRestart(){this.run(async()=>{await c.core.restart(),this.notice="Restart requested. Home Assistant will be unreachable for a moment."})}};$.styles=[G,K];w([M({attribute:!1})],$.prototype,"info",2);w([h()],$.prototype,"busy",2);w([h()],$.prototype,"error",2);w([h()],$.prototype,"notice",2);w([h()],$.prototype,"scanned",2);w([h()],$.prototype,"scannedHost",2);w([h()],$.prototype,"helper",2);w([h()],$.prototype,"certificates",2);w([h()],$.prototype,"removing",2);$=w([W("psm-settings-view")],$);var le=Object.defineProperty,de=Object.getOwnPropertyDescriptor,L=(t,e,s,a)=>{for(var i=a>1?void 0:a?de(e,s):e,n=t.length-1,r;n>=0;n--)(r=t[n])&&(i=(a?r(e,s,i):r(i))||i);return a&&i&&le(e,s,i),i};let C=class extends k{constructor(){super(...arguments),this.busy=!1,this.error="",this.notice="",this.mode="none"}render(){return o`
      ${this.error?o`<div class="banner bad">${this.error}</div>`:l}
      ${this.notice?o`<div class="banner ok">${this.notice}</div>`:l}
      ${this.status.passphrase_set?this.renderConfigured():this.renderSetup()}
      ${this.renderExplainer()}
    `}renderSetup(){return o`
      <div class="card">
        <h2>Set a passphrase</h2>
        <p class="hint">
          Optional. Credentials in the protected tier are encrypted with this passphrase, which is
          never written to disk. The vault locks on every add-on restart until you re-enter it.
        </p>
        <form @submit=${this.onCreate}>
          <label>
            <span>Passphrase, at least 10 characters</span>
            <input name="passphrase" type="password" autocomplete="new-password" required />
          </label>
          <label>
            <span>Confirm</span>
            <input name="confirm" type="password" autocomplete="new-password" required />
          </label>
          <div class="actions">
            <button class="primary" ?disabled=${this.busy} type="submit">
              ${this.busy?"Calibrating…":"Set passphrase"}
            </button>
          </div>
        </form>
      </div>
    `}renderConfigured(){const{unlocked:t,retry_after:e,failed_attempts:s,kdf_n:a}=this.status;return o`
      <div class="card">
        <div class="row">
          <h2 class="grow">Vault</h2>
          <span class="pill ${t?"ok":"warn"}">${t?"unlocked":"locked"}</span>
        </div>
        <p class="hint">
          ${t?"Protected credentials are available until the add-on restarts.":"Protected repositories cannot be reached until you unlock."}
        </p>

        ${t?this.renderUnlocked():this.renderUnlock(e,s)}

        <dl style="margin-top:16px">
          <dt>Key derivation</dt>
          <dd>scrypt, cost ${a??"unknown"}</dd>
          <dt>Auto lock</dt>
          <dd>
            ${this.status.auto_lock_minutes>0?`after ${this.status.auto_lock_minutes} idle minutes`:"disabled"}
          </dd>
        </dl>
      </div>
      ${this.mode==="change"?this.renderChange():l}
      ${this.mode==="remove"?this.renderRemove():l}
    `}renderUnlock(t,e){return o`
      <form @submit=${this.onUnlock}>
        <label>
          <span>Passphrase</span>
          <input name="passphrase" type="password" autocomplete="current-password" required />
        </label>
        ${t>0?o`<div class="banner warn">
              ${e} failed ${e===1?"attempt":"attempts"}. Wait
              ${Math.ceil(t)}s before trying again.
            </div>`:l}
        <div class="actions">
          <button class="primary" ?disabled=${this.busy||t>0} type="submit">Unlock</button>
        </div>
      </form>
    `}renderUnlocked(){return o`
      <div class="actions">
        <button @click=${this.onLock} ?disabled=${this.busy}>Lock now</button>
        <button @click=${()=>this.mode=this.mode==="change"?"none":"change"}>
          Change passphrase
        </button>
        <button class="danger" @click=${()=>this.mode=this.mode==="remove"?"none":"remove"}>
          Remove passphrase
        </button>
      </div>
    `}renderChange(){return o`
      <div class="card">
        <h3>Change passphrase</h3>
        <p class="hint">Secrets are re-wrapped, not re-encrypted, so this is quick.</p>
        <form @submit=${this.onChange}>
          <label><span>Current</span><input name="current" type="password" required /></label>
          <label><span>New</span><input name="next" type="password" required /></label>
          <div class="actions">
            <button class="primary" ?disabled=${this.busy} type="submit">Change</button>
            <button type="button" @click=${()=>this.mode="none"}>Cancel</button>
          </div>
        </form>
      </div>
    `}renderRemove(){return o`
      <div class="card">
        <h3>Remove passphrase</h3>
        <div class="banner warn">
          Every protected credential moves down to the unattended tier, where it is protected only
          by a key file on disk. Background updates will keep working after a reboot.
        </div>
        <form @submit=${this.onRemove}>
          <label><span>Confirm with your passphrase</span><input name="passphrase" type="password" required /></label>
          <div class="actions">
            <button class="danger" ?disabled=${this.busy} type="submit">Remove passphrase</button>
            <button type="button" @click=${()=>this.mode="none"}>Cancel</button>
          </div>
        </form>
      </div>
    `}renderExplainer(){return o`
      <div class="card">
        <h3>What the two tiers mean</h3>
        <dl style="margin-top:10px">
          <dt><span class="pill plain">unattended</span></dt>
          <dd>
            Encrypted with a key file on disk, excluded from Home Assistant backups. Survives
            reboots so updates run without you. Does not protect against someone with root access.
          </dd>
          <dt style="margin-top:8px"><span class="pill plain">protected</span></dt>
          <dd>
            Encrypted with your passphrase. Protects against a stolen device or backup. Unavailable
            until unlocked, so these repositories are skipped by background checks while locked.
          </dd>
        </dl>
      </div>
    `}async run(t,e){this.busy=!0,this.error="",this.notice="";try{const s=await t();this.notice=e,this.mode="none",this.dispatchEvent(new CustomEvent("vault-changed",{detail:s,bubbles:!0,composed:!0}))}catch(s){this.error=s instanceof A?s.message:String(s),this.dispatchEvent(new CustomEvent("vault-refresh",{bubbles:!0,composed:!0}))}finally{this.busy=!1}}onCreate(t){t.preventDefault();const e=t.target,s=new FormData(e),a=String(s.get("passphrase")??"");if(a!==String(s.get("confirm")??"")){this.error="The two passphrases do not match";return}this.run(()=>c.vault.setPassphrase(a),"Passphrase set, vault unlocked")}onUnlock(t){t.preventDefault();const e=new FormData(t.target);this.run(()=>c.vault.unlock(String(e.get("passphrase")??"")),"Vault unlocked")}onLock(){this.run(()=>c.vault.lock(),"Vault locked")}onChange(t){t.preventDefault();const e=new FormData(t.target);this.run(()=>c.vault.change(String(e.get("current")??""),String(e.get("next")??"")),"Passphrase changed")}onRemove(t){t.preventDefault();const e=new FormData(t.target);this.run(()=>c.vault.remove(String(e.get("passphrase")??"")),"Passphrase removed")}};C.styles=[G,K];L([M({attribute:!1})],C.prototype,"status",2);L([h()],C.prototype,"busy",2);L([h()],C.prototype,"error",2);L([h()],C.prototype,"notice",2);L([h()],C.prototype,"mode",2);C=L([W("psm-vault-view")],C);var ce=Object.defineProperty,pe=Object.getOwnPropertyDescriptor,I=(t,e,s,a)=>{for(var i=a>1?void 0:a?pe(e,s):e,n=t.length-1,r;n>=0;n--)(r=t[n])&&(i=(a?r(e,s,i):r(i))||i);return a&&i&&ce(e,s,i),i};const he=[["repos","Repositories"],["credentials","Credentials"],["vault","Vault"],["settings","Settings"]],ue=nt`
  :host {
    display: block;
    min-height: 100vh;
    background: var(--psm-bg);
    color: var(--psm-fg);
    font: 14px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  }
  .page {
    max-width: 940px;
    margin: 0 auto;
    padding: 20px 16px 48px;
  }
  h1 {
    margin: 0 0 14px;
    font-size: 22px;
    font-weight: 600;
  }
  nav {
    display: flex;
    gap: 4px;
    flex-wrap: wrap;
    border-bottom: 1px solid var(--psm-line);
    margin-bottom: 16px;
  }
  button.tab {
    border: none;
    border-bottom: 2px solid transparent;
    border-radius: 0;
    padding: 9px 14px;
    color: var(--psm-muted);
    display: inline-flex;
    align-items: center;
    gap: 7px;
  }
  button.tab:hover {
    color: var(--psm-fg);
  }
  button.tab.active {
    color: var(--psm-accent);
    border-bottom-color: var(--psm-accent);
  }
  .dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    display: inline-block;
  }
  .dot.ok {
    background: var(--psm-ok);
  }
  .dot.warn {
    background: var(--psm-warn);
  }
`;let P=class extends k{constructor(){super(...arguments),this.tab="repos",this.credentials=[],this.fatal=""}connectedCallback(){super.connectedCallback(),this.bootstrap(),this.addEventListener("vault-changed",t=>{this.status=t.detail,this.loadCredentials()}),this.addEventListener("vault-refresh",()=>{this.loadStatus()}),this.addEventListener("credentials-changed",()=>{this.loadCredentials()})}render(){if(this.fatal)return o`<div class="page"><div class="banner bad">${this.fatal}</div></div>`;if(!this.status)return o`<div class="page"><div class="empty">Loading…</div></div>`;const t=this.status.passphrase_set&&!this.status.unlocked;return o`
      <div class="page">
        <h1>Private Sources</h1>
        <nav>
          ${he.map(([e,s])=>o`
              <button class="tab ${this.tab===e?"active":""}" @click=${()=>this.tab=e}>
                ${s}
                ${e==="vault"&&this.status?.passphrase_set?o`<span class="dot ${this.status.unlocked?"ok":"warn"}"></span>`:l}
              </button>
            `)}
        </nav>

        ${t&&this.tab!=="vault"?o`<div class="banner warn">
              The vault is locked. Protected repositories cannot be reached until you unlock it on
              the Vault tab.
            </div>`:l}

        <main>${this.renderTab()}</main>
      </div>
    `}renderTab(){const t=this.status;switch(this.tab){case"vault":return o`<psm-vault-view .status=${t}></psm-vault-view>`;case"credentials":return o`<psm-credentials-view .status=${t}></psm-credentials-view>`;case"settings":return o`<psm-settings-view .info=${this.info}></psm-settings-view>`;default:return o`<psm-repos-view
          .status=${t}
          .credentials=${this.credentials}
        ></psm-repos-view>`}}async bootstrap(){this.applyTheme();try{const[t,e]=await Promise.all([c.info(),c.vault.status()]);this.info=t,this.status=e,await this.loadCredentials()}catch(t){this.fatal=t instanceof A?t.message:String(t)}}async applyTheme(){const t=window.matchMedia("(prefers-color-scheme: dark)").matches;try{const e=await c.theme(t),s=document.documentElement;for(const[a,i]of Object.entries(e.variables))s.style.setProperty(`--${a}`,i)}catch{}}async loadStatus(){try{this.status=await c.vault.status()}catch{}}async loadCredentials(){try{this.credentials=await c.credentials.list()}catch{this.credentials=[]}}};P.styles=[G,K,ue];I([h()],P.prototype,"tab",2);I([h()],P.prototype,"status",2);I([h()],P.prototype,"info",2);I([h()],P.prototype,"credentials",2);I([h()],P.prototype,"fatal",2);P=I([W("psm-app")],P);
