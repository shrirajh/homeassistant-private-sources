(function(){const t=document.createElement("link").relList;if(t&&t.supports&&t.supports("modulepreload"))return;for(const i of document.querySelectorAll('link[rel="modulepreload"]'))a(i);new MutationObserver(i=>{for(const r of i)if(r.type==="childList")for(const o of r.addedNodes)o.tagName==="LINK"&&o.rel==="modulepreload"&&a(o)}).observe(document,{childList:!0,subtree:!0});function s(i){const r={};return i.integrity&&(r.integrity=i.integrity),i.referrerPolicy&&(r.referrerPolicy=i.referrerPolicy),i.crossOrigin==="use-credentials"?r.credentials="include":i.crossOrigin==="anonymous"?r.credentials="omit":r.credentials="same-origin",r}function a(i){if(i.ep)return;i.ep=!0;const r=s(i);fetch(i.href,r)}})();const Fe=globalThis,nt=Fe.ShadowRoot&&(Fe.ShadyCSS===void 0||Fe.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,rt=Symbol(),gt=new WeakMap;let Ut=class{constructor(t,s,a){if(this._$cssResult$=!0,a!==rt)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=t,this.t=s}get styleSheet(){let t=this.o;const s=this.t;if(nt&&t===void 0){const a=s!==void 0&&s.length===1;a&&(t=gt.get(s)),t===void 0&&((this.o=t=new CSSStyleSheet).replaceSync(this.cssText),a&&gt.set(s,t))}return t}toString(){return this.cssText}};const as=e=>new Ut(typeof e=="string"?e:e+"",void 0,rt),I=(e,...t)=>{const s=e.length===1?e[0]:t.reduce((a,i,r)=>a+(o=>{if(o._$cssResult$===!0)return o.cssText;if(typeof o=="number")return o;throw Error("Value passed to 'css' function must be a 'css' function result: "+o+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(i)+e[r+1],e[0]);return new Ut(s,e,rt)},ns=(e,t)=>{if(nt)e.adoptedStyleSheets=t.map(s=>s instanceof CSSStyleSheet?s:s.styleSheet);else for(const s of t){const a=document.createElement("style"),i=Fe.litNonce;i!==void 0&&a.setAttribute("nonce",i),a.textContent=s.cssText,e.appendChild(a)}},ft=nt?e=>e:e=>e instanceof CSSStyleSheet?(t=>{let s="";for(const a of t.cssRules)s+=a.cssText;return as(s)})(e):e;const{is:rs,defineProperty:os,getOwnPropertyDescriptor:ls,getOwnPropertyNames:ds,getOwnPropertySymbols:cs,getPrototypeOf:hs}=Object,Ve=globalThis,$t=Ve.trustedTypes,ps=$t?$t.emptyScript:"",us=Ve.reactiveElementPolyfillSupport,Ee=(e,t)=>e,ze={toAttribute(e,t){switch(t){case Boolean:e=e?ps:null;break;case Object:case Array:e=e==null?e:JSON.stringify(e)}return e},fromAttribute(e,t){let s=e;switch(t){case Boolean:s=e!==null;break;case Number:s=e===null?null:Number(e);break;case Object:case Array:try{s=JSON.parse(e)}catch{s=null}}return s}},ot=(e,t)=>!rs(e,t),vt={attribute:!0,type:String,converter:ze,reflect:!1,useDefault:!1,hasChanged:ot};Symbol.metadata??=Symbol("metadata"),Ve.litPropertyMetadata??=new WeakMap;let ke=class extends HTMLElement{static addInitializer(t){this._$Ei(),(this.l??=[]).push(t)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(t,s=vt){if(s.state&&(s.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(t)&&((s=Object.create(s)).wrapped=!0),this.elementProperties.set(t,s),!s.noAccessor){const a=Symbol(),i=this.getPropertyDescriptor(t,a,s);i!==void 0&&os(this.prototype,t,i)}}static getPropertyDescriptor(t,s,a){const{get:i,set:r}=ls(this.prototype,t)??{get(){return this[s]},set(o){this[s]=o}};return{get:i,set(o){const d=i?.call(this);r?.call(this,o),this.requestUpdate(t,d,a)},configurable:!0,enumerable:!0}}static getPropertyOptions(t){return this.elementProperties.get(t)??vt}static _$Ei(){if(this.hasOwnProperty(Ee("elementProperties")))return;const t=hs(this);t.finalize(),t.l!==void 0&&(this.l=[...t.l]),this.elementProperties=new Map(t.elementProperties)}static finalize(){if(this.hasOwnProperty(Ee("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(Ee("properties"))){const s=this.properties,a=[...ds(s),...cs(s)];for(const i of a)this.createProperty(i,s[i])}const t=this[Symbol.metadata];if(t!==null){const s=litPropertyMetadata.get(t);if(s!==void 0)for(const[a,i]of s)this.elementProperties.set(a,i)}this._$Eh=new Map;for(const[s,a]of this.elementProperties){const i=this._$Eu(s,a);i!==void 0&&this._$Eh.set(i,s)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(t){const s=[];if(Array.isArray(t)){const a=new Set(t.flat(1/0).reverse());for(const i of a)s.unshift(ft(i))}else t!==void 0&&s.push(ft(t));return s}static _$Eu(t,s){const a=s.attribute;return a===!1?void 0:typeof a=="string"?a:typeof t=="string"?t.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(t=>this.enableUpdating=t),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(t=>t(this))}addController(t){(this._$EO??=new Set).add(t),this.renderRoot!==void 0&&this.isConnected&&t.hostConnected?.()}removeController(t){this._$EO?.delete(t)}_$E_(){const t=new Map,s=this.constructor.elementProperties;for(const a of s.keys())this.hasOwnProperty(a)&&(t.set(a,this[a]),delete this[a]);t.size>0&&(this._$Ep=t)}createRenderRoot(){const t=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return ns(t,this.constructor.elementStyles),t}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(t=>t.hostConnected?.())}enableUpdating(t){}disconnectedCallback(){this._$EO?.forEach(t=>t.hostDisconnected?.())}attributeChangedCallback(t,s,a){this._$AK(t,a)}_$ET(t,s){const a=this.constructor.elementProperties.get(t),i=this.constructor._$Eu(t,a);if(i!==void 0&&a.reflect===!0){const r=(a.converter?.toAttribute!==void 0?a.converter:ze).toAttribute(s,a.type);this._$Em=t,r==null?this.removeAttribute(i):this.setAttribute(i,r),this._$Em=null}}_$AK(t,s){const a=this.constructor,i=a._$Eh.get(t);if(i!==void 0&&this._$Em!==i){const r=a.getPropertyOptions(i),o=typeof r.converter=="function"?{fromAttribute:r.converter}:r.converter?.fromAttribute!==void 0?r.converter:ze;this._$Em=i;const d=o.fromAttribute(s,r.type);this[i]=d??this._$Ej?.get(i)??d,this._$Em=null}}requestUpdate(t,s,a,i=!1,r){if(t!==void 0){const o=this.constructor;if(i===!1&&(r=this[t]),a??=o.getPropertyOptions(t),!((a.hasChanged??ot)(r,s)||a.useDefault&&a.reflect&&r===this._$Ej?.get(t)&&!this.hasAttribute(o._$Eu(t,a))))return;this.C(t,s,a)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(t,s,{useDefault:a,reflect:i,wrapped:r},o){a&&!(this._$Ej??=new Map).has(t)&&(this._$Ej.set(t,o??s??this[t]),r!==!0||o!==void 0)||(this._$AL.has(t)||(this.hasUpdated||a||(s=void 0),this._$AL.set(t,s)),i===!0&&this._$Em!==t&&(this._$Eq??=new Set).add(t))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(s){Promise.reject(s)}const t=this.scheduleUpdate();return t!=null&&await t,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(const[i,r]of this._$Ep)this[i]=r;this._$Ep=void 0}const a=this.constructor.elementProperties;if(a.size>0)for(const[i,r]of a){const{wrapped:o}=r,d=this[i];o!==!0||this._$AL.has(i)||d===void 0||this.C(i,void 0,r,d)}}let t=!1;const s=this._$AL;try{t=this.shouldUpdate(s),t?(this.willUpdate(s),this._$EO?.forEach(a=>a.hostUpdate?.()),this.update(s)):this._$EM()}catch(a){throw t=!1,this._$EM(),a}t&&this._$AE(s)}willUpdate(t){}_$AE(t){this._$EO?.forEach(s=>s.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(t)),this.updated(t)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(t){return!0}update(t){this._$Eq&&=this._$Eq.forEach(s=>this._$ET(s,this[s])),this._$EM()}updated(t){}firstUpdated(t){}};ke.elementStyles=[],ke.shadowRootOptions={mode:"open"},ke[Ee("elementProperties")]=new Map,ke[Ee("finalized")]=new Map,us?.({ReactiveElement:ke}),(Ve.reactiveElementVersions??=[]).push("2.1.2");const lt=globalThis,bt=e=>e,Be=lt.trustedTypes,wt=Be?Be.createPolicy("lit-html",{createHTML:e=>e}):void 0,Wt="$lit$",oe=`lit$${Math.random().toFixed(9).slice(2)}$`,Ft="?"+oe,ms=`<${Ft}>`,ve=document,He=()=>ve.createComment(""),De=e=>e===null||typeof e!="object"&&typeof e!="function",dt=Array.isArray,gs=e=>dt(e)||typeof e?.[Symbol.iterator]=="function",Ze=`[ 	
\f\r]`,Pe=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,yt=/-->/g,kt=/>/g,ge=RegExp(`>|${Ze}(?:([^\\s"'>=/]+)(${Ze}*=${Ze}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),xt=/'/g,_t=/"/g,zt=/^(?:script|style|textarea|title)$/i,Bt=e=>(t,...s)=>({_$litType$:e,strings:t,values:s}),n=Bt(1),le=Bt(2),Z=Symbol.for("lit-noChange"),l=Symbol.for("lit-nothing"),At=new WeakMap,$e=ve.createTreeWalker(ve,129);function qt(e,t){if(!dt(e)||!e.hasOwnProperty("raw"))throw Error("invalid template strings array");return wt!==void 0?wt.createHTML(t):t}const fs=(e,t)=>{const s=e.length-1,a=[];let i,r=t===2?"<svg>":t===3?"<math>":"",o=Pe;for(let d=0;d<s;d++){const c=e[d];let u,f,g=-1,C=0;for(;C<c.length&&(o.lastIndex=C,f=o.exec(c),f!==null);)C=o.lastIndex,o===Pe?f[1]==="!--"?o=yt:f[1]!==void 0?o=kt:f[2]!==void 0?(zt.test(f[2])&&(i=RegExp("</"+f[2],"g")),o=ge):f[3]!==void 0&&(o=ge):o===ge?f[0]===">"?(o=i??Pe,g=-1):f[1]===void 0?g=-2:(g=o.lastIndex-f[2].length,u=f[1],o=f[3]===void 0?ge:f[3]==='"'?_t:xt):o===_t||o===xt?o=ge:o===yt||o===kt?o=Pe:(o=ge,i=void 0);const F=o===ge&&e[d+1].startsWith("/>")?" ":"";r+=o===Pe?c+ms:g>=0?(a.push(u),c.slice(0,g)+Wt+c.slice(g)+oe+F):c+oe+(g===-2?d:F)}return[qt(e,r+(e[s]||"<?>")+(t===2?"</svg>":t===3?"</math>":"")),a]};class Ne{constructor({strings:t,_$litType$:s},a){let i;this.parts=[];let r=0,o=0;const d=t.length-1,c=this.parts,[u,f]=fs(t,s);if(this.el=Ne.createElement(u,a),$e.currentNode=this.el.content,s===2||s===3){const g=this.el.content.firstChild;g.replaceWith(...g.childNodes)}for(;(i=$e.nextNode())!==null&&c.length<d;){if(i.nodeType===1){if(i.hasAttributes())for(const g of i.getAttributeNames())if(g.endsWith(Wt)){const C=f[o++],F=i.getAttribute(g).split(oe),Q=/([.?@])?(.*)/.exec(C);c.push({type:1,index:r,name:Q[2],strings:F,ctor:Q[1]==="."?vs:Q[1]==="?"?bs:Q[1]==="@"?ws:Ge}),i.removeAttribute(g)}else g.startsWith(oe)&&(c.push({type:6,index:r}),i.removeAttribute(g));if(zt.test(i.tagName)){const g=i.textContent.split(oe),C=g.length-1;if(C>0){i.textContent=Be?Be.emptyScript:"";for(let F=0;F<C;F++)i.append(g[F],He()),$e.nextNode(),c.push({type:2,index:++r});i.append(g[C],He())}}}else if(i.nodeType===8)if(i.data===Ft)c.push({type:2,index:r});else{let g=-1;for(;(g=i.data.indexOf(oe,g+1))!==-1;)c.push({type:7,index:r}),g+=oe.length-1}r++}}static createElement(t,s){const a=ve.createElement("template");return a.innerHTML=t,a}}function Ae(e,t,s=e,a){if(t===Z)return t;let i=a!==void 0?s._$Co?.[a]:s._$Cl;const r=De(t)?void 0:t._$litDirective$;return i?.constructor!==r&&(i?._$AO?.(!1),r===void 0?i=void 0:(i=new r(e),i._$AT(e,s,a)),a!==void 0?(s._$Co??=[])[a]=i:s._$Cl=i),i!==void 0&&(t=Ae(e,i._$AS(e,t.values),i,a)),t}class $s{constructor(t,s){this._$AV=[],this._$AN=void 0,this._$AD=t,this._$AM=s}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(t){const{el:{content:s},parts:a}=this._$AD,i=(t?.creationScope??ve).importNode(s,!0);$e.currentNode=i;let r=$e.nextNode(),o=0,d=0,c=a[0];for(;c!==void 0;){if(o===c.index){let u;c.type===2?u=new Le(r,r.nextSibling,this,t):c.type===1?u=new c.ctor(r,c.name,c.strings,this,t):c.type===6&&(u=new ys(r,this,t)),this._$AV.push(u),c=a[++d]}o!==c?.index&&(r=$e.nextNode(),o++)}return $e.currentNode=ve,i}p(t){let s=0;for(const a of this._$AV)a!==void 0&&(a.strings!==void 0?(a._$AI(t,a,s),s+=a.strings.length-2):a._$AI(t[s])),s++}}class Le{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(t,s,a,i){this.type=2,this._$AH=l,this._$AN=void 0,this._$AA=t,this._$AB=s,this._$AM=a,this.options=i,this._$Cv=i?.isConnected??!0}get parentNode(){let t=this._$AA.parentNode;const s=this._$AM;return s!==void 0&&t?.nodeType===11&&(t=s.parentNode),t}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(t,s=this){t=Ae(this,t,s),De(t)?t===l||t==null||t===""?(this._$AH!==l&&this._$AR(),this._$AH=l):t!==this._$AH&&t!==Z&&this._(t):t._$litType$!==void 0?this.$(t):t.nodeType!==void 0?this.T(t):gs(t)?this.k(t):this._(t)}O(t){return this._$AA.parentNode.insertBefore(t,this._$AB)}T(t){this._$AH!==t&&(this._$AR(),this._$AH=this.O(t))}_(t){this._$AH!==l&&De(this._$AH)?this._$AA.nextSibling.data=t:this.T(ve.createTextNode(t)),this._$AH=t}$(t){const{values:s,_$litType$:a}=t,i=typeof a=="number"?this._$AC(t):(a.el===void 0&&(a.el=Ne.createElement(qt(a.h,a.h[0]),this.options)),a);if(this._$AH?._$AD===i)this._$AH.p(s);else{const r=new $s(i,this),o=r.u(this.options);r.p(s),this.T(o),this._$AH=r}}_$AC(t){let s=At.get(t.strings);return s===void 0&&At.set(t.strings,s=new Ne(t)),s}k(t){dt(this._$AH)||(this._$AH=[],this._$AR());const s=this._$AH;let a,i=0;for(const r of t)i===s.length?s.push(a=new Le(this.O(He()),this.O(He()),this,this.options)):a=s[i],a._$AI(r),i++;i<s.length&&(this._$AR(a&&a._$AB.nextSibling,i),s.length=i)}_$AR(t=this._$AA.nextSibling,s){for(this._$AP?.(!1,!0,s);t!==this._$AB;){const a=bt(t).nextSibling;bt(t).remove(),t=a}}setConnected(t){this._$AM===void 0&&(this._$Cv=t,this._$AP?.(t))}}class Ge{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(t,s,a,i,r){this.type=1,this._$AH=l,this._$AN=void 0,this.element=t,this.name=s,this._$AM=i,this.options=r,a.length>2||a[0]!==""||a[1]!==""?(this._$AH=Array(a.length-1).fill(new String),this.strings=a):this._$AH=l}_$AI(t,s=this,a,i){const r=this.strings;let o=!1;if(r===void 0)t=Ae(this,t,s,0),o=!De(t)||t!==this._$AH&&t!==Z,o&&(this._$AH=t);else{const d=t;let c,u;for(t=r[0],c=0;c<r.length-1;c++)u=Ae(this,d[a+c],s,c),u===Z&&(u=this._$AH[c]),o||=!De(u)||u!==this._$AH[c],u===l?t=l:t!==l&&(t+=(u??"")+r[c+1]),this._$AH[c]=u}o&&!i&&this.j(t)}j(t){t===l?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,t??"")}}class vs extends Ge{constructor(){super(...arguments),this.type=3}j(t){this.element[this.name]=t===l?void 0:t}}class bs extends Ge{constructor(){super(...arguments),this.type=4}j(t){this.element.toggleAttribute(this.name,!!t&&t!==l)}}class ws extends Ge{constructor(t,s,a,i,r){super(t,s,a,i,r),this.type=5}_$AI(t,s=this){if((t=Ae(this,t,s,0)??l)===Z)return;const a=this._$AH,i=t===l&&a!==l||t.capture!==a.capture||t.once!==a.once||t.passive!==a.passive,r=t!==l&&(a===l||i);i&&this.element.removeEventListener(this.name,this,a),r&&this.element.addEventListener(this.name,this,t),this._$AH=t}handleEvent(t){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,t):this._$AH.handleEvent(t)}}class ys{constructor(t,s,a){this.element=t,this.type=6,this._$AN=void 0,this._$AM=s,this.options=a}get _$AU(){return this._$AM._$AU}_$AI(t){Ae(this,t)}}const ks=lt.litHtmlPolyfillSupport;ks?.(Ne,Le),(lt.litHtmlVersions??=[]).push("3.3.3");const xs=(e,t,s)=>{const a=s?.renderBefore??t;let i=a._$litPart$;if(i===void 0){const r=s?.renderBefore??null;a._$litPart$=i=new Le(t.insertBefore(He(),r),r,void 0,s??{})}return i._$AI(e),i};const ct=globalThis;let w=class extends ke{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){const t=super.createRenderRoot();return this.renderOptions.renderBefore??=t.firstChild,t}update(t){const s=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(t),this._$Do=xs(s,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return Z}};w._$litElement$=!0,w.finalized=!0,ct.litElementHydrateSupport?.({LitElement:w});const _s=ct.litElementPolyfillSupport;_s?.({LitElement:w});(ct.litElementVersions??=[]).push("4.2.2");const y=e=>(t,s)=>{s!==void 0?s.addInitializer(()=>{customElements.define(e,t)}):customElements.define(e,t)};const As={attribute:!0,type:String,converter:ze,reflect:!1,hasChanged:ot},Ss=(e=As,t,s)=>{const{kind:a,metadata:i}=s;let r=globalThis.litPropertyMetadata.get(i);if(r===void 0&&globalThis.litPropertyMetadata.set(i,r=new Map),a==="setter"&&((e=Object.create(e)).wrapped=!0),r.set(s.name,e),a==="accessor"){const{name:o}=s;return{set(d){const c=t.get.call(this);t.set.call(this,d),this.requestUpdate(o,c,e,!0,d)},init(d){return d!==void 0&&this.C(o,void 0,e,d),d}}}if(a==="setter"){const{name:o}=s;return function(d){const c=this[o];t.call(this,d),this.requestUpdate(o,c,e,!0,d)}}throw Error("Unsupported decorator location: "+a)};function v(e){return(t,s)=>typeof s=="object"?Ss(e,t,s):((a,i,r)=>{const o=i.hasOwnProperty(r);return i.constructor.createProperty(r,a),o?Object.getOwnPropertyDescriptor(i,r):void 0})(e,t,s)}function h(e){return v({...e,state:!0,attribute:!1})}const Cs=(e,t,s)=>(s.configurable=!0,s.enumerable=!0,Reflect.decorate&&typeof t!="object"&&Object.defineProperty(e,t,s),s);function ue(e,t){return(s,a,i)=>{const r=o=>o.renderRoot?.querySelector(e)??null;return Cs(s,a,{get(){return r(this)}})}}class b extends Error{constructor(t,s,a,i){super(a),this.status=t,this.code=s,this.detail=i,this.name="ApiError"}}let St=!1;function Ct(e){e!==St&&(St=e,window.dispatchEvent(new CustomEvent("psm-away",{detail:e})))}async function Ts(e,t,s){for(let a=0;;a++){let i="";try{const r=await fetch(e,{method:t,headers:{"Content-Type":"application/json"},body:s===void 0?void 0:JSON.stringify(s)}),o=await r.text();if(![502,503,504].includes(r.status)||o.startsWith("{"))return Ct(!1),[r,o];i=r.statusText}catch(r){i=String(r)}if(Ct(!0),t!=="GET"||a>60)throw new b(0,"Away",t==="GET"?"Home Assistant does not answer":"Home Assistant did not answer, so it is not known whether this was done. Look again in a minute",a>60?i:void 0);await new Promise(r=>setTimeout(r,Math.min(500*(a+1),3e3)))}}async function m(e,t="GET",s){const[a,i]=await Ts(e,t,s);let r={};if(i)try{r=JSON.parse(i)}catch{r={error:i.slice(0,200)}}if(!a.ok)throw new b(a.status,String(r.code??"Error"),String(r.error??a.statusText),r.detail?String(r.detail):void 0);return r}function X(e){const t=Object.entries(e).filter(s=>!!s[1]);return new URLSearchParams(t).toString()}const p={info:()=>m("api/info"),theme:e=>m(`api/theme?dark=${e?1:0}`),vault:{status:()=>m("api/vault"),setPassphrase:e=>m("api/vault/passphrase","POST",{passphrase:e}),change:(e,t)=>m("api/vault/passphrase","PUT",{current:e,new:t}),remove:e=>m("api/vault/passphrase","DELETE",{passphrase:e}),unlock:e=>m("api/vault/unlock","POST",{passphrase:e}),lock:()=>m("api/vault/lock","POST"),recoveryCode:()=>m("api/vault/recovery-code","POST"),recover:e=>m("api/vault/recover","POST",{code:e})},credentials:{list:()=>m("api/credentials"),create:e=>m("api/credentials","POST",e),remove:e=>m(`api/credentials/${e}`,"DELETE"),rotate:e=>m(`api/credentials/${e}/rotate`,"POST"),rename:(e,t)=>m(`api/credentials/${e}/label`,"PUT",{label:t}),setTier:(e,t)=>m(`api/credentials/${e}/tier`,"PUT",{tier:t}),test:(e,t)=>m(`api/credentials/${e}/test`,"POST",{url:t})},repos:{list:()=>m("api/repos"),add:e=>m("api/repos","POST",e),patch:(e,t)=>m(`api/repos/${e}`,"PATCH",t),remove:(e,t=!1)=>m(`api/repos/${e}?entries=${t?1:0}`,"DELETE"),refs:e=>m(`api/repos/${e}/refs`),releases:e=>m(`api/repos/${e}/releases`),refresh:e=>m(`api/repos/${e}/refresh`,"POST"),install:(e,t,s,a=!1)=>m(`api/repos/${e}/install`,"POST",{ref:t,access:s,quick:a}),review:async(e,t,s)=>{for(;;){const a=await m(`api/repos/${e}/review${t?`?ref=${encodeURIComponent(t)}`:""}`);if(!("reading"in a))return a;s?.(a.reading),await new Promise(i=>setTimeout(i,300))}},setOwn:(e,t)=>m(`api/repos/${e}/own`,"PUT",{own:t}),process:e=>m(`api/repos/${e}/process`),processes:()=>m("api/processes"),allow:(e,t)=>m(`api/repos/${e}/allow`,"POST",{allowed_by:t}),refuse:(e,t,s=!0)=>m(`api/repos/${e}/refuse`,"POST",{names:t,refused:s}),permissions:e=>m(`api/repos/${e}/permissions`),source:(e,t,s)=>m(`api/repos/${e}/source?${X({file:t.file,package:t.package,ref:s})}`),report:(e,t,s)=>m(`api/repos/${e}/report?${X({ref:t,finding:s})}`),ai:(e,t)=>m(`api/repos/${e}/ai?${X({ref:t})}`),beginAi:(e,t)=>m(`api/repos/${e}/ai?${X({ref:t})}`,"POST"),pauseAi:(e,t)=>m(`api/repos/${e}/ai/pause?${X({ref:t})}`,"POST"),diagnostics:(e,t)=>m(`api/repos/${e}/diagnostics?${X({ref:t})}`),entries:e=>m(`api/repos/${e}/entries`),setAccess:(e,t)=>m(`api/repos/${e}/access`,"PUT",t),setMachine:(e,t)=>m(`api/repos/${e}/machine`,"PUT",{machine:t}),uninstall:(e,t=!1)=>m(`api/repos/${e}/uninstall`,"POST",{entries:t}),addException:(e,t,s)=>m(`api/repos/${e}/age-exceptions`,"POST",{sha:t,note:s}),removeException:(e,t)=>m(`api/repos/${e}/age-exceptions/${t}`,"DELETE")},access:()=>m("api/access"),choices:()=>m("api/access/choices"),history:()=>m("api/access/history"),permissions:()=>m("api/permissions"),ai:{settings:()=>m("api/ai"),save:e=>m("api/ai","PUT",e),models:(e,t)=>m("api/ai/models","POST",{url:e,key:t})},usage:{about:()=>m("api/usage"),over:(e,t)=>m(`api/usage/${encodeURIComponent(e)}?${X({range:t})}`)},ahead:{about:()=>m("api/ahead"),save:e=>m("api/ahead","PUT",e),go:(e,t)=>m(`api/ahead/${e}`,"POST",{do:t}),details:e=>m(`api/ahead/${e}`),difference:(e,t)=>m(`api/ahead/${e}/difference?${X({name:t})}`),report:(e,t=!1)=>m(`api/ahead/${e}/report?${X({all:t?"1":void 0})}`)},machines:{list:()=>m("api/machines"),pair:e=>m("api/machines","POST",e),forget:e=>m(`api/machines/${encodeURIComponent(e)}`,"DELETE")},hacs:{list:()=>m("api/hacs"),takeOver:e=>m(`api/hacs/${encodeURIComponent(e)}/take-over`,"POST")},certificates:{list:()=>m("api/certificates"),add:e=>m("api/certificates","POST",{pem:e}),remove:e=>m(`api/certificates/${e}`,"DELETE")},hosts:{scan:(e,t=22)=>m("api/hosts/scan","POST",{host:e,port:t}),trust:e=>m("api/hosts/trust","POST",{lines:e})},updates:{check:()=>m("api/updates/check","POST")},core:{restart:()=>m("api/core/restart","POST")},helper:{status:()=>m("api/helper"),install:()=>m("api/helper/install","POST")}},A=I`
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
`,S=I`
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

  .hint {
    color: var(--psm-muted);
    font-size: 13px;
  }
  p.hint {
    margin: 0 0 16px;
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
    flex: 1 1 150px;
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

  .chips {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    align-items: center;
    margin-bottom: 6px;
  }
  .chips:empty {
    display: none;
  }
  .chip {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    max-width: 100%;
    padding: 3px 4px 3px 10px;
    border-radius: 999px;
    border: 1px solid var(--psm-line);
    font-size: 12px;
    overflow-wrap: anywhere;
    color: var(--psm-fg);
  }
  button.cross {
    border: 0;
    padding: 0 7px;
    font-size: 15px;
    line-height: 22px;
    color: var(--psm-muted);
  }

  .question {
    display: flex;
    flex-wrap: wrap;
    gap: 8px 14px;
    align-items: center;
    padding: 8px 0;
    border-bottom: 1px solid var(--psm-line);
    font-size: 13px;
  }
  .question > div:first-child {
    flex: 1 1 260px;
    min-width: 0;
    overflow-wrap: anywhere;
  }

  code,
  .version {
    font-size: 13px;
    font-weight: 400;
    color: var(--psm-muted);
  }
  .version .one {
    white-space: nowrap;
  }
  .version .name {
    color: var(--psm-fg);
    font-weight: 500;
  }
  .version .sha {
    font-family: ui-monospace, "Cascadia Code", Consolas, monospace;
    font-size: 12px;
  }
  .version svg {
    width: 12px;
    height: 12px;
    margin-right: 3px;
    vertical-align: -1px;
    fill: none;
    stroke: currentColor;
    stroke-width: 1.5;
    stroke-linejoin: round;
  }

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
    border-left: 3px solid var(--psm-warn);
    color: var(--psm-fg);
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
    overflow-wrap: anywhere;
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

  button.link {
    border: 0;
    padding: 0;
    color: var(--psm-accent);
    text-align: left;
  }
  :focus-visible {
    outline: 2px solid var(--psm-accent);
    outline-offset: 2px;
  }
  .sr {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
  }
`,me=I`
  .pill.ask {
    background: color-mix(in srgb, var(--psm-accent) 16%, transparent);
    color: color-mix(in srgb, var(--psm-accent) 75%, var(--psm-fg));
  }
  .pill.wild {
    border: 1px solid var(--psm-bad);
    color: var(--psm-bad);
  }
  .pill.list {
    border: 1px solid var(--psm-line);
    color: var(--psm-fg);
    white-space: normal;
    border-radius: 10px;
    overflow-wrap: anywhere;
  }
  .mark {
    font-size: 11px;
    color: var(--psm-muted);
    white-space: nowrap;
  }
  .mark::before {
    content: "";
    display: inline-block;
    width: 8px;
    height: 8px;
    margin-right: 5px;
    border-radius: 50%;
    background: var(--psm-muted);
  }
  .mark.enforced::before {
    background: var(--psm-ok);
  }
  .mark.tried::before {
    background: var(--psm-accent);
  }
  .mark.guessed::before {
    background: transparent;
    border: 2px solid var(--psm-muted);
  }
  .mark.none::before {
    background: var(--psm-bad);
  }

  .group > header {
    display: flex;
    gap: 10px;
    align-items: baseline;
    padding-bottom: 4px;
  }
  .group h2 {
    font-size: 16px;
  }
  .perm {
    display: flex;
    flex-wrap: wrap;
    gap: 8px 16px;
    padding: 12px 0;
    border-top: 1px solid var(--psm-line);
  }
  .perm > div:first-child {
    flex: 1 1 340px;
    min-width: 0;
  }
  .perm h3 {
    font-size: 14px;
  }
  .perm p {
    margin: 2px 0 0;
  }
  .perm .act {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
    align-content: flex-start;
    justify-content: flex-end;
  }
  @media (max-width: 600px) {
    .perm .act {
      justify-content: flex-start;
    }
    .card {
      padding: 14px 14px;
    }
  }
  .want {
    margin-top: 8px;
    padding: 8px 10px;
    border-radius: 8px;
    background: color-mix(in srgb, var(--psm-accent) 7%, transparent);
    font-size: 13px;
    overflow-wrap: anywhere;
  }
  .want .row {
    margin-top: 6px;
  }

  .note {
    margin-top: 8px;
    padding: 8px 10px;
    border-left: 3px solid var(--psm-warn);
    background: color-mix(in srgb, var(--psm-warn) 9%, transparent);
    font-size: 13px;
  }
  .danger-box {
    margin: 0 0 12px;
    padding: 14px 18px;
    border: 2px solid var(--psm-bad);
    border-radius: var(--psm-radius);
    background: color-mix(in srgb, var(--psm-bad) 8%, var(--psm-card));
  }
  .danger-box h3 {
    color: var(--psm-bad);
    margin-bottom: 4px;
  }
  .danger-box p {
    margin: 0;
  }

  summary {
    cursor: pointer;
  }

  dialog {
    width: min(720px, calc(100vw - 24px));
    max-height: calc(100vh - 24px);
    padding: 0;
    border: 1px solid var(--psm-line);
    border-radius: var(--psm-radius);
    background: var(--psm-card);
    color: var(--psm-fg);
  }
  dialog::backdrop {
    background: rgba(0, 0, 0, 0.5);
  }
  dialog .in {
    display: flex;
    flex-direction: column;
    max-height: calc(100vh - 26px);
  }
  dialog .body {
    overflow: auto;
    padding: 18px 20px;
  }
  dialog footer {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
    padding: 12px 20px;
    border-top: 1px solid var(--psm-line);
  }

  .seg {
    display: inline-flex;
    border: 1px solid var(--psm-line);
    border-radius: 8px;
    overflow: hidden;
  }
  .seg button {
    border: 0;
    border-radius: 0;
  }
  .seg button + button {
    border-left: 1px solid var(--psm-line);
  }
  .seg button[aria-pressed="true"] {
    background: color-mix(in srgb, var(--psm-accent) 20%, transparent);
    font-weight: 600;
  }
  .part {
    padding: 12px 0;
    border-top: 1px solid var(--psm-line);
  }
  .checks {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(190px, 1fr));
    gap: 2px 14px;
  }
  .checks label {
    display: flex;
    gap: 7px;
    align-items: center;
    margin: 0;
    padding: 3px 0;
    font-size: 13px;
    color: var(--psm-fg);
    overflow-wrap: anywhere;
  }
  .checks input,
  input[type="radio"],
  input[type="checkbox"] {
    width: auto;
    flex: none;
  }
`;var Ps=Object.defineProperty,Es=Object.getOwnPropertyDescriptor,H=(e,t,s,a)=>{for(var i=a>1?void 0:a?Es(t,s):t,r=e.length-1,o;r>=0;r--)(o=e[r])&&(i=(a?o(t,s,i):o(i))||i);return a&&i&&Ps(t,s,i),i};const Tt=400,fe=1600;function xe(e){const t=e.line?`:${e.line}${e.column&&e.column>1?`:${e.column}`:""}`:"";return`${e.package?`${e.package}, `:""}${e.file}${t}`}const Os=e=>/\.(py|m?js|html?|json|ya?ml|css|svg|toml|txt|ts)$/i.test(e.file)||e.file.startsWith("source/")||/^(compiled|starts programs|opens connections|loads more code|runs Python|looks into)/.test(e.why??"");function ht(e,t){return e?.length?n`<div class="row" style="gap:4px 12px; margin-top:4px">
    ${[...new Map(e.map(s=>[xe(s),s])).values()].map(s=>Os(s)?n`<button class="link mono" title=${s.why??"Show this line"} @click=${()=>t(s)}>
            ${xe(s)}
          </button>`:n`<span class="mono hint">${xe(s)}</span>`)}
  </div>`:l}let N=class extends w{constructor(){super(...arguments),this.heading="",this.lines=[],this.report="",this.isPrivate=!1,this.error="",this.said="",this.whole=!1,this.notes=new Map,this.file=""}async show(e,t,s){this.begin(xe(t)),this.place=t;try{this.lines=(await p.repos.source(e,t,s)).text.split(/\r?\n/),this.annotate(e,t,s)}catch(a){this.error=a instanceof b?a.message:String(a)}await this.updateComplete,this.renderRoot.querySelector(".here mark, .here")?.scrollIntoView({block:"center"})}async annotate(e,t,s){const a=await p.repos.diagnostics(e,s).catch(()=>{}),i=new Map;for(const r of a?.diagnostics??[]){if(r.data.file!==t.file||(r.data.package??null)!==(t.package??null))continue;const o=r.range.start.line+1;i.set(o,[...i.get(o)??[],r])}this.notes=i}async ask(e,t,s){this.begin(`${s?"One finding":"The whole report"}, for somebody else to look into`);try{const{text:a,private:i}=await p.repos.report(e,t,s);this.report=a,this.isPrivate=i,await this.updateComplete,await this.copy()}catch(a){this.error=a instanceof b?a.message:String(a)}}async give(e,t,s){this.begin(e),this.file=t;try{this.report=(await s).text,await this.updateComplete,await this.copy()}catch(a){this.error=a instanceof b?a.message:String(a)}}begin(e){this.heading=e,this.file="extension-review.md",this.isPrivate=!1,this.place=void 0,this.lines=[],this.report=this.error=this.said="",this.whole=!1,this.notes=new Map,this.dialog.showModal()}async copy(){const e=this.renderRoot.querySelector("textarea");try{await navigator.clipboard.writeText(this.report),this.said="Copied. Paste it into any AI, or send it to somebody."}catch{e?.select(),this.said=document.execCommand("copy")?"Copied. Paste it into any AI, or send it to somebody.":"Your browser did not allow copying. The text is selected: press Ctrl+C."}}download(){const e=document.createElement("a");e.href=URL.createObjectURL(new Blob([this.report],{type:"text/markdown"})),e.download=this.file,e.click(),URL.revokeObjectURL(e.href)}render(){return n`<dialog aria-label=${this.heading}>
      <div class="in" style=${this.report?"":"height:calc(100vh - 26px)"}>
        <div class="body" style="flex:none; padding-bottom:12px">
          <h2 style="overflow-wrap:anywhere">${this.heading}</h2>
          ${this.place?.why?n`<p class="hint" style="margin:0">${this.place.why}</p>`:l}
          ${this.error?n`<div class="banner bad" style="margin:8px 0 0">${this.error}</div>`:l}
          ${this.report?this.renderReport():l}
        </div>
        ${this.lines.length?n`<pre class="code" tabindex="0">${this.renderLines()}</pre>`:l}
        <footer>
          ${this.report?n`<button class="primary" @click=${this.copy}>Copy</button>
                <button @click=${this.download}>Download</button>`:l}
          <span class="grow"></span>
          <button @click=${()=>this.dialog.close()}>Close</button>
        </footer>
      </div>
    </dialog>`}renderReport(){return n`
      ${this.said?n`<div class="banner ok" style="margin:8px 0 0">${this.said}</div>`:l}
      ${this.isPrivate?n`<div class="note">
            This has lines of a private repository in it. Whoever you give it to can read them.
          </div>`:l}
      <textarea readonly aria-label="Report" style="margin-top:10px" .value=${this.report}></textarea>
    `}renderLines(){const e=this.place?.line??1,t=this.whole?1:Math.max(e-Tt,1),s=this.whole?this.lines.length:Math.min(e+Tt,this.lines.length),a=t>1||s<this.lines.length?n`<div class="line"><b></b><span>
            <button class="small" @click=${()=>this.whole=!0}>Show all ${this.lines.length} lines</button>
          </span></div>`:l;return n`${a}${this.lines.slice(t-1,s).map((i,r)=>{const o=t+r,d=o===this.place?.line;return n`<div class="line ${d?"here":""}"><b>${o}</b><span>${d?this.renderHere(i):i.length>fe?`${i.slice(0,300)}…`:i}${this.notes.get(o)?.map(c=>n`<div class="said of-${c.source}">
          ${c.source==="ai"?n`<b>An AI:</b> `:l}${c.message}${c.data.details?n`<span class="hint"> ${c.data.details}</span>`:l}
        </div>`)}</span></div>`})}`}renderHere(e){const t=(this.place?.column??0)-1;if(t<0)return e.length>fe?`${e.slice(0,fe)}…`:e;const s=/^[\w$]+|^[^\w\s]/.exec(e.slice(t))?.[0]??e.slice(t,t+1),a=e.length>fe?Math.max(t-fe/2,0):0,i=e.length>fe?t+fe/2:e.length;return n`${a?"…":""}${e.slice(a,t)}<mark>${s}</mark>${e.slice(t+s.length,i)}${i<e.length?"…":""}`}};N.styles=[A,S,me,I`
      dialog {
        width: min(1100px, calc(100vw - 24px));
      }
      pre {
        margin: 0;
        font: 12px/1.6 ui-monospace, "Cascadia Code", Consolas, monospace;
        tab-size: 4;
      }
      .code {
        overflow: auto;
        flex: 1;
        min-height: 200px;
        border-top: 1px solid var(--psm-line);
      }
      .line {
        display: flex;
        padding-right: 16px;
      }
      .line > b {
        flex: 0 0 64px;
        padding-right: 14px;
        text-align: right;
        font-weight: 400;
        color: var(--psm-muted);
        user-select: none;
      }
      .line > span {
        flex: 1;
        min-width: 0;
        white-space: pre-wrap;
        overflow-wrap: anywhere;
      }
      .line.here {
        background: color-mix(in srgb, var(--psm-warn) 18%, transparent);
      }
      .said {
        margin: 2px 0 6px;
        padding: 4px 10px;
        border-left: 3px solid var(--psm-warn);
        background: color-mix(in srgb, var(--psm-warn) 10%, transparent);
        font: 13px/1.5 inherit;
        font-family: var(--psm-font, system-ui, sans-serif);
        white-space: normal;
      }
      .said.of-ai {
        border-color: var(--psm-accent);
        background: color-mix(in srgb, var(--psm-accent) 10%, transparent);
      }
      mark {
        background: var(--psm-warn);
        color: #000;
      }
      textarea {
        min-height: 46vh;
      }
    `];H([h()],N.prototype,"heading",2);H([h()],N.prototype,"place",2);H([h()],N.prototype,"lines",2);H([h()],N.prototype,"report",2);H([h()],N.prototype,"isPrivate",2);H([h()],N.prototype,"error",2);H([h()],N.prototype,"said",2);H([h()],N.prototype,"whole",2);H([h()],N.prototype,"notes",2);H([ue("dialog")],N.prototype,"dialog",2);N=H([y("psm-code")],N);const Je=new Set(["sign-in","psm","hidden-text","talks-to-ai","obfuscated","starts-with-python","past-its-permissions","changes-code","runs-text","loads-code","opens-doors","listens-in","tried-protected","talks-aside","hidden-code","packed-code","native-no-source","native-reaches","loads-objects"]);let Me=class extends w{constructor(){super(...arguments),this.flags=[],this.fresh=!1}tell(e,t){this.dispatchEvent(new CustomEvent(e,{detail:t,bubbles:!0,composed:!0}))}render(){const e=this.flags.map(s=>({...s,places:s.places.filter(a=>!a.package)})).filter(s=>s.places.length||s.tried),t=new Map;for(const s of this.flags)for(const a of s.places){if(!a.package)continue;const i=t.get(a.package)??[],r=i.find(o=>o.name===s.name);r?r.places.push(a):i.push({...s,places:[a]}),t.set(a.package,i)}return n`
      ${e.map(s=>this.renderFlag(s))}
      ${t.size?n`<details style="margin-top:10px">
            <summary>
              <b>In the Python packages that come along: ${t.size===1?"1 package":`${t.size} packages`}</b>
            </summary>
            <p class="hint">
              Libraries do more of this for good reasons. They run with the same rights as the extension.
            </p>
            ${[...t].map(([s,a])=>n`<details class="part">
                <summary>
                  ${s}
                  <span class="hint">
                    ${a.length===1?"1 thing":`${a.length} things`}${a.some(i=>Je.has(i.name))?", look at this":""}
                  </span>
                </summary>
                ${a.map(i=>this.renderFlag(i))}
              </details>`)}
          </details>`:l}
    `}renderFlag(e){return n`<div class="perm">
      <div>
        <h3>${e.means}</h3>
        ${e.tried?n`<details>
              <summary class="hint">${e.count===1?"Once":`${e.count} times`}</summary>
              ${e.examples?.map(t=>n`<div class="mono hint">${t}</div>`)}
            </details>`:ht(e.places,t=>this.tell("show-code",t))}
      </div>
      <div class="act">
        ${e.tried?n`<span class="mark tried">Tried while running</span>`:n`<span class="mark guessed">Guessed from the code</span>`}
        ${this.fresh?n`<span class="pill ask">New</span>`:l}
        <span class="pill ${Je.has(e.name)?"bad":"plain"}">
          ${Je.has(e.name)?"Look at this":"Worth knowing"}
        </span>
        ${e.tried?l:n`<button class="small" @click=${()=>this.tell("ask-somebody",`flag:${e.name}`)}>
              Copy for an AI
            </button>`}
      </div>
    </div>`}};Me.styles=[A,S,me];H([v({attribute:!1})],Me.prototype,"flags",2);H([v({attribute:!1})],Me.prototype,"fresh",2);Me=H([y("psm-flags")],Me);var Rs=Object.defineProperty,Is=Object.getOwnPropertyDescriptor,D=(e,t,s,a)=>{for(var i=a>1?void 0:a?Is(t,s):t,r=e.length-1,o;r>=0;r--)(o=e[r])&&(i=(a?o(t,s,i):o(i))||i);return a&&i&&Rs(t,s,i),i};const Hs=2e3,Ds=8,Pt={1:["bad","Serious, it says"],2:["warn","Look at this"],3:["plain","Worth knowing"]},Ns=Array.from({length:24},(e,t)=>t),et=e=>`${String(e).padStart(2,"0")}:00`,Ms=I`
  .bar {
    height: 8px;
    border-radius: 4px;
    background: var(--psm-line);
    overflow: hidden;
  }
  .bar > div {
    height: 100%;
    background: var(--psm-accent);
    transition: width 0.4s;
  }
`;let Se=class extends w{constructor(){super(...arguments),this.error=""}connectedCallback(){super.connectedCallback(),this.load()}disconnectedCallback(){super.disconnectedCallback(),window.clearTimeout(this.timer)}async load(){window.clearTimeout(this.timer);try{const{settings:t,versions:s}=await p.ahead.about();this.settings=t,this.versions=s,this.error=""}catch(t){this.error=t instanceof b?t.message:String(t)}const e=this.versions?.some(t=>t.state==="comparing"||t.state==="reading"||t.at_once);this.isConnected&&(this.timer=window.setTimeout(()=>{this.load()},e?Hs:3e4))}render(){const{settings:e,versions:t}=this;return n`
      ${this.error?n`<div class="banner bad">${this.error}</div>`:l}
      <p class="hint" style="margin:0 2px 16px">
        When a new version of Home Assistant or its operating system is offered, its code is compared with
        the one that you have, and an AI reads what is different. So there is something to begin with when
        you decide about the update. None of this installs, allows or holds back anything: functions that are
        new stay out of reach for extensions, whatever is said here.
      </p>
      ${t?.length===0?n`<div class="card empty">Home Assistant does not say which versions there are.</div>`:t?.map(s=>n`<psm-ahead-version
              .one=${s} .settings=${e}
              .waits=${t.some(a=>a!==s&&(a.state==="comparing"||a.state==="reading"))} @went=${()=>{this.load()}}
            ></psm-ahead-version>`)}
      ${e?this.renderWhen(e):l}
    `}renderWhen(e){const t=(s,a)=>n`<select name=${s}>
      ${Ns.map(i=>n`<option value=${i} ?selected=${i===a}>${et(i)}</option>`)}
    </select>`;return n`<div class="card">
      <h2>When</h2>
      ${e.ai?l:n`<p class="hint">
            By itself this only happens with an AI, which you can set up on the Settings tab. Without one you
            can start it here, and get the list of what is different.
          </p>`}
      <form @change=${this.onSave}>
        <label class="inline">
          <input name="on" type="checkbox" .checked=${e.on} />
          <span>Look through new versions by itself</span>
        </label>
        <div class="grid2">
          <label><span>From</span>${t("from",e.from)}</label>
          <label><span>Until</span>${t("to",e.to)}</label>
        </div>
      </form>
      <p class="hint" style="margin:0">
        ${e.from===e.to?"At any time of the day.":"What is not done by then goes on in the next night."}
        The clock there says ${e.clock}.
      </p>
    </div>`}async onSave(e){const t=new FormData(e.currentTarget);try{this.settings=await p.ahead.save({on:t.has("on"),from:Number(t.get("from")),to:Number(t.get("to"))})}catch(s){this.error=s instanceof b?s.message:String(s)}}};Se.styles=[A,S];D([h()],Se.prototype,"versions",2);D([h()],Se.prototype,"settings",2);D([h()],Se.prototype,"error",2);Se=D([y("psm-ahead-view")],Se);let L=class extends w{constructor(){super(...arguments),this.waits=!1,this.rest={},this.error="",this.diffs=new Map,this.open=new Set,this.shown="",this.polls=0}willUpdate(){const{one:e}=this;if(!e.compared||e.state==="comparing")return;this.polls+=1;const t=`${e.after} ${e.state}`;(t!==this.shown||e.state==="reading"&&this.polls%Ds===0)&&(this.shown.startsWith(`${e.after} `)||(this.diffs=new Map),this.shown=t,this.load())}async load(){try{const e=await p.ahead.details(this.one.what);this.entries=e.entries,this.rest=e.rest}catch(e){this.error=e instanceof b?e.message:String(e)}}async go(e){this.error="";try{await p.ahead.go(this.one.what,e)}catch(t){this.error=t instanceof b?t.message:String(t)}this.dispatchEvent(new CustomEvent("went"))}render(){const{one:e}=this,t=e.state!==null,s=t&&e.installed===e.after;return n`<section class="card group">
      <header style="flex-wrap:wrap">
        <h2 class="grow">${e.name} ${t?e.after:e.installed}</h2>
        ${t?n`<span class="pill ${s?"ok":"warn"}">${s?"You have it":`You have ${e.installed??e.before}`}</span>`:n`<span class="pill ok">Nothing newer</span>`}
      </header>
      ${this.error?n`<div class="banner bad">${this.error}</div>`:l}
      ${t?n`
            ${this.renderState()}
            <p class="row" style="margin:0 0 10px; gap:4px 16px; font-size:13px">
              ${e.links?.map(a=>n`<a href=${a.url} target="_blank" rel="noopener noreferrer">${a.text}</a>`)}
            </p>
            ${e.compared&&this.entries?this.renderFound(this.entries):l}
          `:l}
      <psm-code></psm-code>
    </section>`}renderState(){const{one:e,settings:t}=this,s=(i,r)=>n`<button class="small" @click=${()=>{this.go(r)}}>${i}</button>`,a=e.why?n`<div class="banner warn">${e.why}. It is tried again in an hour.</div>`:l;if(e.state==="comparing")return n`<div class="banner ok" role="status">
        Getting the code of both versions and comparing it. That takes some minutes.
      </div>`;if(e.state==="reading"){const i=e.units?Math.round(e.done/e.units*100):0;return n`<div style="margin:4px 0 12px">
        <div
          class="bar" role="progressbar" aria-label="Reading what is different"
          aria-valuemin="0" aria-valuemax="100" aria-valuenow=${i}
        ><div style="width:${i}%"></div></div>
        <div class="row" style="margin-top:6px">
          <span class="hint grow" role="status">
            ${e.done} of ${e.units} parts read, the riskiest first.
            ${e.now?.length?n`Now: <span class="mono">${e.now.join(", ")}</span>`:l}
          </span>
          ${s("Pause","pause")}
        </div>
      </div>`}if(e.state==="paused")return n`${a}<div class="row" style="margin-bottom:10px">
        <span class="hint grow">Paused.</span>${s("Go on now","now")}${s("Go on at night","on")}
      </div>`;if(e.state==="open"){const i=t?.on&&t.ai,r=t&&t.from!==t.to?`between ${et(t.from)} and ${et(t.to)}`:"soon";return n`${a}<div class="row" style="margin-bottom:10px">
        <span class="hint grow">
          ${e.at_once?this.waits?"It begins when the other one is done.":"It begins in a moment.":i?`It ${e.compared?"goes on":"is looked through"} ${r}.`:"It has not been looked through."}
        </span>
        ${e.at_once?l:s(e.compared?"Go on now":"Look through it now","now")}
      </div>`}return l}renderFound(e){const t=i=>e.filter(i),s=this.one.state!=="done",a=t(i=>i.doubts.length>0).length;return n`
      <div class="row" style="margin-bottom:8px">
        <button class="small" @click=${()=>this.give(!1)}>Copy what stands out for an AI</button>
        <button class="small" @click=${()=>this.give(!0)}>The whole report</button>
      </div>
      ${a?n`<div class="banner bad">
            The AI has overlooked something that was put there as a test, next to ${a} of these. Do not rely
            on what it says there.
          </div>`:l}
      ${this.renderGroup("What you may have to do something about","An AI's guess. It can be wrong.",t(i=>i.todo))}
      ${this.renderGroup("New risks","Found by comparing the code, whatever an AI says about them.",t(i=>i.group==="risks"&&!i.todo))}
      ${this.renderGroup("What an AI has noticed","Guesses, the most serious first.",t(i=>i.group==="noted"&&!i.todo))}
      ${Object.entries(this.rest).map(([i,r])=>n`<details>
          <summary>${i}: ${r.length}</summary>
          <ul>
            ${r.map(o=>n`<li>${o}</li>`)}
          </ul>
        </details>`)}
      ${this.renderFolded(s?"Not read by an AI yet":"Not read by an AI",t(i=>i.group==="missed"&&!i.todo))}
      ${this.renderFolded("Nothing to report, says an AI",t(i=>i.group==="plain"&&!i.todo))}
    `}renderGroup(e,t,s){return s.length?n`<h4 style="margin-bottom:0">${e}: ${s.length}</h4>
      <p class="hint" style="margin:0 0 6px">${t}</p>
      ${s.map(a=>this.renderOne(a))}`:l}renderFolded(e,t){return t.length?n`<details
      ?open=${this.open.has(e)}
      @toggle=${s=>{const a=new Set(this.open);a[s.currentTarget.open?"add":"delete"](e),this.open=a}}
    >
      <summary>${e}: ${t.length}</summary>
      ${this.open.has(e)?t.map(s=>this.renderOne(s)):l}
    </details>`:l}renderOne(e){const t=this.diffs.get(e.name),[s,a]=e.lines,i=e.part==="function"?e.name.split(":")[1]:void 0;return n`<div class="perm">
      <div>
        ${e.findings.map(r=>this.renderSaid(r))}
        ${e.risks.length?n`<ul>
              ${e.risks.map(r=>n`<li>${r}</li>`)}
            </ul>`:l}
        ${e.summary?n`<p class="hint">An AI about it: ${e.summary}${e.unsure?` It could not tell: ${e.unsure}`:""}</p>`:l}
        ${e.missed&&e.missed!=="Nobody was asked"?n`<p class="hint">It said nothing about this: ${e.missed}</p>`:l}
        <p>
          ${i?n`<span class="mono">${i}</span>, `:l}<span class="mono hint">${e.file}:${s}</span>
          ${e.has_diff?n`<button class="link" aria-expanded=${t!==void 0} @click=${()=>{this.toggle(e)}}>
                ${t===void 0?"What has changed":"Hide it"}
              </button>`:n`<span class="hint">(${a-s+1} new lines)</span>`}
        </p>
        ${t===void 0?l:js(t)}
      </div>
      <div class="act">
        ${e.part==="function"?n`<span class="mark ${e.listed?"enforced":"none"}" title=${e.listed?"Somebody has been through this function as it is now, for this version of the app":"It has changed since somebody went through what extensions may use, or it is new"}>
              ${e.listed?"Reviewed for extensions":"Not reviewed for extensions"}
            </span>`:l}
      </div>
    </div>`}renderSaid(e){const[t,s]=Pt[e.severity]??Pt[3];return n`<div style="margin-bottom:6px">
      <h3>${e.message} <span class="pill ${t}">${s}</span></h3>
      <p>${e.data.details} ${e.data.sure==="yes"?l:n`<span class="hint">It is not sure.</span>`}</p>
    </div>`}async toggle(e){const t=new Map(this.diffs);if(t.has(e.name))t.delete(e.name);else try{t.set(e.name,(await p.ahead.difference(this.one.what,e.name)).diff)}catch(s){this.error=s instanceof b?s.message:String(s)}this.diffs=t}give(e){const{what:t,name:s,after:a}=this.one;this.dialog.give(`${s} ${a}: ${e?"the whole report":"what stands out"}`,`${t==="core"?"home-assistant":"home-assistant-os"}-${a}.md`,p.ahead.report(t,e))}};L.styles=[A,S,me,Ms,I`
      pre {
        margin: 8px 0 0;
        max-height: 420px;
        overflow: auto;
        font: 12px/1.55 ui-monospace, "Cascadia Code", Consolas, monospace;
        border: 1px solid var(--psm-line);
        border-radius: 8px;
        padding: 8px 0;
      }
      pre span {
        display: block;
        padding: 0 12px;
        white-space: pre-wrap;
        overflow-wrap: anywhere;
      }
      pre .more {
        background: color-mix(in srgb, var(--psm-ok) 14%, transparent);
      }
      pre .less {
        background: color-mix(in srgb, var(--psm-bad) 13%, transparent);
      }
      pre .at {
        color: var(--psm-muted);
      }
      summary {
        cursor: pointer;
        padding: 6px 0;
        font-size: 14px;
        font-weight: 600;
      }
      ul {
        margin: 2px 0 8px;
        padding-left: 20px;
        font-size: 13px;
        overflow-wrap: anywhere;
      }
      .perm ul {
        margin: 4px 0 0;
      }
      a {
        color: var(--psm-accent);
      }
    `];D([v({attribute:!1})],L.prototype,"one",2);D([v({attribute:!1})],L.prototype,"settings",2);D([v({type:Boolean})],L.prototype,"waits",2);D([h()],L.prototype,"entries",2);D([h()],L.prototype,"rest",2);D([h()],L.prototype,"error",2);D([h()],L.prototype,"diffs",2);D([h()],L.prototype,"open",2);D([ue("psm-code")],L.prototype,"dialog",2);L=D([y("psm-ahead-version")],L);function js(e){const t={"+":"more","-":"less","@":"at"};return n`<pre tabindex="0">${e.split(`
`).filter(s=>!/^(---|\+\+\+) (before|now)/.test(s)).map(s=>n`<span class=${t[s[0]??""]??""}>${s||" "}</span>`)}</pre>`}const tt={enforced:["Enforced","The sandbox holds it to this, whatever its code says"],tried:["Tried while running","It did this, and was refused"],guessed:["Guessed from the code","Read from its text without running it. It may be wrong, and something may be missing"],declared:["Declared by the add-on","The Supervisor holds an add-on to what it declares"],none:["Not enforced","Nothing holds it to this"]},_e=e=>n`<span class="mark ${e}" title=${tt[e][1]}>${tt[e][0]}</span>`,Et={allowed:["ok","Allowed"],denied:["plain","Denied"],asking:["ask","Asking"],never:["plain","Never asked"]},Vt=e=>n`<span class="pill ${Et[e.state][0]}">${Et[e.state][1]}</span>`,Ls={area:"area ",label:"label ",type:"all of the kind ",integration:"all of "};function pt(e){const t=`${e.by?Ls[e.by]??"":""}${e.text}`;return e.never?`never ${t}`:e.write===void 0?t:`${t} (${e.write?"change":"read"})`}function Gt(e){if(e.state!=="allowed"||e.how==="none"||e.wide&&!e.kind)return l;const t=e.items.map(pt);if(e.wide){const a=e.scope,i=a?a.ha==="all"&&a.ext==="all"?": all entities":a.ha==="all"?": all of Home Assistant's":": all of other extensions'":"",r=e.items.some(o=>o.never)||a&&a.sens.length<5;return n`<span class="pill wild" title=${t.join(", ")}>
      Everything${i}${r?", with exceptions":""}
    </span>`}if(!t.length)return l;const s=t.slice(0,3).join(", ")+(t.length>3?` and ${t.length-3} more`:"");return n`<span class="pill list" title=${t.join(", ")}>List: ${s}</span>`}function st(e){if(!e)return"never so far";const t=(Date.now()/1e3-e)/60;return t<2?"just now":t<90?`${Math.round(t)} minutes ago`:t<2160?`${Math.round(t/60)} hours ago`:`${Math.round(t/1440)} days ago`}const Ot=(e,t)=>e.permissions.find(s=>s.id===t),Oe=e=>e.how==="enforced"?e.permissions.filter(t=>t.asking.length).length:0,Us=(e,t,s)=>e===1?`1 ${t}`:`${e} ${s}`,Yt="Updates of your own extensions install with one click. Nothing about their code is asked, and they may do everything that Home Assistant can. The Python packages that they bring along are still looked at, for those are not yours.";function Kt(e){if(e.category==="plugin")return"A card. It runs in the browser of whoever looks at it, and can do all that they can.";if(e.category==="theme")return"Colours and the like. It does nothing by itself.";if(e.own)return e.how==="enforced"?"Your own. It may do everything, in a process of its own.":"Your own. It runs inside Home Assistant and may do everything.";const t=e.permissions.filter(o=>o.state==="allowed");if(e.how==="declared")return t.length?"An add-on, held to the rights that it declares.":"An add-on without special rights.";if(e.how==="none")return"Runs inside Home Assistant and can do everything that Home Assistant can.";if(t.filter(o=>["configuration","commands","supervisor","core"].includes(o.id)).length)return"It has been allowed something that lets it do anything Home Assistant can.";const a=(o,d)=>{const c=Ot(e,o);return c.state!=="allowed"?`${d} only its own entities`:c.scope&&c.wide&&c.scope.ha!==c.scope.ext?`${d} all entities of ${c.scope.ha==="all"?"Home Assistant":"other extensions"}`:c.wide?`${d} ${c.items.some(u=>u.never)?"all entities but some":"all entities"}`:`${d} its own entities and those on a list`},i=Ot(e,"internet"),r=i.state!=="allowed"?"has no internet access":i.wide?"reaches the whole internet":`reaches ${Us(i.items.length,"address","addresses")} on the internet`;return`It ${a("see","sees")}, ${a("control","controls")} and ${r}.`}const Rt={ha:"none",ext:"none",rules:[],sens:[]},Ws={files:[],secrets:[],storage:[],integrations:[],calls:[],actions:[],starts:[],hears:[],topics:[],native:[],loads:[]};function ee(e){const t=structuredClone(e??{});return{...t,permissions:t.permissions??[],devices:t.devices??[],network:{internet:t.network?.internet??"none",lan:t.network?.lan??"none",hosts:t.network?.hosts??[]},shares:{...structuredClone(Ws),...t.shares},see:{...structuredClone(Rt),...t.see},control:{...structuredClone(Rt),...t.control}}}function It(e,[,t,s]){return t==="entity"?e.id===s:t==="area"?e.areas.includes(s):t==="label"?e.labels.includes(s):t==="type"?s===e.type||s===`${e.type}:${e.of}`:e.whose===s}function Fs(e,t){const s=e.ext?t.ext:t.ha;if(t.rules.some(i=>i[0]==="deny"&&It(e,i)))return!1;const a=t.rules.filter(i=>i[0]==="allow"&&It(e,i));return a.some(i=>i[1]==="entity"||i[1]==="integration")||a.length&&s!=="none"?!0:s==="all"&&(!e.sens||t.sens.includes(e.sens))}function zs(e,t,s=[]){const a=new Map(e.entities.map(r=>[r.id,r])),i=(r,o=[])=>{const d=a.get(r);return!d||o.includes(r)?!d:d.whose&&s.includes(d.whose)?!0:Fs(d,t)&&d.members.every(c=>i(c,[...o,r]))};return new Set(e.entities.filter(r=>i(r.id)).map(r=>r.id))}const Bs=e=>e.ha==="all"||e.ext==="all";function it(e){if(e.how==="guessed")return e.opens??e.name;const t=e.times&&e.times>1?`, ${e.times} times`:"";return`${e.opens??e.name}${t}`}const te=(e,t)=>e.find(s=>s.id===t),Zt={secret:"secrets",storage:"storage",integration:"integrations",call:"calls",action:"actions",start:"starts",hear:"hears",topic:"topics",native:"native",load:"loads"};function at(e,t){const s=ee(e),a=(i,r)=>i.includes(r)?i:[...i,r];for(const{allowed_by:i}of t){if(i.permission&&(s.permissions=a(s.permissions,String(i.permission))),i.device&&(s.devices=a(s.devices,String(i.device))),i.network&&(s.network[i.network]="all"),i.host){s.network.hosts=a(s.network.hosts,String(i.host));const r=/^(10|127|169\.254|172\.(1[6-9]|2\d|3[01])|192\.168)\.|^f[cde]|\.(local|lan|home|internal)$/i.test(String(i.host))?"lan":"internet";s.network[r]==="none"&&(s.network[r]="listed")}if(i.file){const r=String(i.file),o=!!i.write||s.shares.files.some(d=>d.path===r&&d.write);s.shares.files=[...s.shares.files.filter(d=>d.path!==r),{path:r,write:o}]}for(const r of["see","control"]){if(!i[r])continue;const[o,...d]=String(i[r]).split(":"),c=d.length?["allow",o,d.join(":")]:["allow","entity",o];s[r].rules.some(u=>u[1]===c[1]&&u[2]===c[2])||s[r].rules.push(c),d.length&&s[r].ha==="none"&&(s[r].ha="list")}for(const[r,o]of Object.entries(Zt))i[r]&&i[r]!=="*"&&(s.shares[o]=a(s.shares[o],String(i[r])))}return s}var qs=Object.defineProperty,Ye=(e,t,s,a)=>{for(var i=void 0,r=e.length-1,o;r>=0;r--)(o=e[r])&&(i=o(t,s,i)||i);return i&&qs(t,s,i),i};function je(e){return e instanceof b?`${e.message}${e.detail?` (${e.detail})`:""}`:String(e)}function ut(e,t){return t.reloaded?`Installed ${e.slug} and loaded it, no restart needed${t.reload_note?`. ${t.reload_note}`:""}`:e.category!=="integration"?`Installed ${e.slug}`:`Installed ${e.slug}. ${t.reload_note??"Restart Home Assistant to load it."}`}function Y(e){if(!e)return"unknown";const t=new Date(e);return Number.isNaN(t.getTime())?e:t.toLocaleString(void 0,{dateStyle:"medium",timeStyle:"short"})}function Jt(e){return e.last_checked?`checked ${st(new Date(`${e.last_checked.replace(" ","T")}Z`).getTime()/1e3)}`:"never checked"}function Re(e){const t=e.of?Math.round(100*e.done/e.of):0;return n`<div role="progressbar" aria-valuenow=${t} aria-valuemin="0" aria-valuemax="100" aria-label="Reading its code">
    <div style="height:4px; border-radius:2px; overflow:hidden; background:color-mix(in srgb, var(--psm-accent) 18%, transparent)">
      <div style="height:100%; width:${Math.max(t,4)}%; background:var(--psm-accent); transition:width 0.3s"></div>
    </div>
    <p class="hint" style="margin:6px 0 0">
      ${e.doing}${e.of?`. ${e.done} of ${e.of} packages are done`:""}
    </p>
  </div>`}class ie extends w{constructor(){super(...arguments),this.busy="",this.error="",this.notice=""}static{this.styles=[A,S,me]}connectedCallback(){super.connectedCallback(),this.begin()}async begin(){try{await this.load()}catch(t){this.error=je(t)}}go(t){this.dispatchEvent(new CustomEvent("go",{detail:t,bubbles:!0,composed:!0}))}async act(t,s,a){this.busy=t,this.error=this.notice="";try{const i=await s();return this.notice=typeof a=="function"?a(i):a,await this.load(),i}catch(i){const r=je(i);await this.load().catch(()=>{}),this.error=r;return}finally{this.busy=""}}async updateNow(t){const s=t.available_ref??void 0;this.reading=void 0,await this.act(t.id,async()=>{try{return await p.repos.review(t.id,s,a=>this.reading=a),this.reading={doing:"Installing it",done:0,of:0},await p.repos.install(t.id,s,void 0,!0)}catch(a){if(!(a instanceof b)||a.code!=="AsksForMore")throw a;this.go({page:"review",id:t.id,ref:s,notice:a.message});return}},a=>a?ut(t,a):""),this.reading=void 0}renderSaid(){return n`
      ${this.error?n`<div class="banner bad" role="alert">${this.error}</div>`:l}
      ${this.notice?n`<div class="banner ok" role="status">${this.notice}</div>`:l}
    `}}Ye([h()],ie.prototype,"busy");Ye([h()],ie.prototype,"error");Ye([h()],ie.prototype,"notice");Ye([h()],ie.prototype,"reading");var Vs=Object.defineProperty,Gs=Object.getOwnPropertyDescriptor,P=(e,t,s,a)=>{for(var i=a>1?void 0:a?Gs(t,s):t,r=e.length-1,o;r>=0;r--)(o=e[r])&&(i=(a?o(t,s,i):o(i))||i);return a&&i&&Vs(t,s,i),i};const Ht=e=>e?Y(`${e.replace(" ","T")}Z`):"never";let k=class extends w{constructor(){super(...arguments),this.items=[],this.busy=!1,this.error="",this.notice="",this.adding=!1,this.kind="ssh",this.importing=!1,this.copied="",this.code="",this.search="",this.only="all",this.open="",this.fresh="",this.asking=""}connectedCallback(){super.connectedCallback(),this.load()}async load(){try{this.items=await p.credentials.list()}catch(e){this.error=e instanceof b?e.message:String(e)}}render(){const e=this.items.filter(a=>this.trouble(a)).length,t=this.items.filter(a=>!a.repos.length).length,s=[`${this.items.length} here`,e?`${e} with a problem`:"",t?`${t} not used`:""];return n`
      ${this.error?n`<div class="banner bad">${this.error}</div>`:l}
      ${this.notice?n`<div class="banner ok">${this.notice}</div>`:l}

      <div class="card">
        <div class="row">
          <div class="grow">
            <h2>Credentials</h2>
            <p class="hint" style="margin:0">
              ${this.items.length?s.filter(Boolean).join(", "):"One for each private repository, so that one that leaks opens nothing else."}
            </p>
          </div>
          ${this.items.some(a=>a.repos.length)?n`<button ?disabled=${this.busy} @click=${()=>this.check(this.items)}>Check all</button>`:l}
          <button class="primary" @click=${()=>this.adding=!this.adding}>
            ${this.adding?"Cancel":"Add credential"}
          </button>
        </div>
      </div>

      ${this.renderRecovery()} ${this.adding?this.renderForm():l}
      ${this.items.length?this.renderList(e,t):l}
    `}trouble(e){return e.lost?"Cannot be read":e.repos.some(t=>t.last_error)?"Last fetch failed":""}locked(e){return e.tier==="protected"&&!this.status.unlocked}name(e){return e.repos.length===1?e.repos[0].name:e.label}found(e){const t=[e.label,e.kind,e.tier,e.username,e.fingerprint,e.public_key,...e.repos.map(s=>`${s.host}/${s.owner}/${s.name}`)].join(`
`).toLowerCase();return this.search.toLowerCase().split(/\s+/).every(s=>t.includes(s))}renderList(e,t){const s=this.items.filter(i=>this.only==="all"||(this.only==="trouble"?this.trouble(i):!i.repos.length)).filter(i=>this.found(i)).sort((i,r)=>+!!this.trouble(r)-+!!this.trouble(i)||this.name(i).localeCompare(this.name(r),void 0,{sensitivity:"base"})),a=(i,r)=>n`<button
      class=${this.only===i?"primary":""}
      aria-pressed=${this.only===i}
      @click=${()=>this.only=i}
    >
      ${r}
    </button>`;return n`<div class="card list">
      ${this.items.length>3||this.search?n`<div class="tools row">
            <input
              type="search"
              placeholder="Name, repository, key or fingerprint"
              aria-label="Search credentials"
              .value=${this.search}
              @input=${i=>this.search=i.target.value.trim()}
            />
            ${e||t?n`${a("all","All")}
                ${e?a("trouble",`With a problem (${e})`):l}
                ${t?a("unused",`Not used (${t})`):l}`:l}
          </div>`:l}
      ${s.length?s.map(i=>this.renderCredential(i)):n`<div class="empty">Nothing like that.</div>`}
    </div>`}renderCredential(e){const t=this.open===e.id,s=this.trouble(e),a=this.name(e),i=[e.repos.length===1?`${e.repos[0].owner} on ${e.repos[0].host}`:"",e.repos.length>1?`${e.repos.length} repositories`:"",e.label.includes(a)?"":e.label];return n`<div class="one ${t?"open":""}">
      <button class="head" aria-expanded=${t} @click=${()=>this.toggle(e)}>
        <span class="arrow" aria-hidden="true">›</span>
        <span class="grow">
          <b>${a}</b>
          <span class="hint">${i.filter(Boolean).join(", ")}</span>
        </span>
        ${s?n`<span class="pill bad">${s}</span>`:l}
        ${this.locked(e)?n`<span class="pill warn">Locked</span>`:l}
        ${e.repos.length?l:n`<span class="pill plain">Not used</span>`}
        ${e.tier==="protected"?n`<span class="pill plain">Protected</span>`:l}
        ${e.kind==="token"?n`<span class="pill plain">Token</span>`:l}
      </button>
      ${t?this.renderMore(e):l}
    </div>`}toggle(e){this.open=this.open===e.id?"":e.id,this.asking=""}renderMore(e){const t=this.locked(e);return n`<div class="more">
      ${e.lost?this.renderLost(e):l} ${this.fresh===e.id?this.renderFresh(e):l}
      ${e.public_key?n`<label style="margin:0">
            <span>Public key</span>
            <span class="key">
              <input readonly .value=${e.public_key} @focus=${s=>s.target.select()} />
              <button @click=${()=>this.copyText(e.id,e.public_key??"")}>
                ${this.copied===e.id?"Copied":"Copy"}
              </button>
            </span>
          </label>`:l}
      <dl>
        ${e.repos.map(s=>n`<dt>Used by</dt>
            <dd>
              <button class="link" @click=${()=>this.go({page:"extension",id:s.id})}>${s.owner}/${s.name}</button>
              <span class="hint">, last fetched ${Ht(s.last_checked)}</span>
              ${s.keys_url&&e.kind==="ssh"?n`<span class="hint">, </span><a href=${s.keys_url} target="_blank" rel="noreferrer">its deploy keys</a>`:l}
              ${s.last_error?n`<div style="color:var(--psm-bad)">${s.last_error}</div>`:l}
            </dd>`)}
        ${e.fingerprint?n`<dt>Fingerprint</dt><dd class="mono">${e.fingerprint}</dd>`:l}
        ${e.username?n`<dt>Username</dt><dd>${e.username}</dd>`:l}
        <dt>Label</dt><dd>${e.label}</dd>
        <dt>Encrypted with</dt>
        <dd>${e.tier==="protected"?"your passphrase":"the key file, so that updates need nobody"}</dd>
        <dt>Made</dt><dd>${Ht(e.created_at)}</dd>
      </dl>
      ${this.asking?this.renderAsking(e):n`<div class="actions">
        ${e.repos.length?n`<button ?disabled=${this.busy||t} @click=${()=>this.check([e])}>Check</button>`:l}
        ${e.kind==="ssh"?n`<button ?disabled=${this.busy||t} @click=${()=>this.asking="rotate"}>Rotate key</button>`:l}
        <button ?disabled=${this.busy} @click=${()=>this.asking="rename"}>Rename</button>
        <button
          ?disabled=${this.busy||e.lost||!this.status.passphrase_set||!this.status.unlocked}
          title=${this.status.passphrase_set?"":"Set a passphrase on the Vault tab first"}
          @click=${()=>this.move(e)}
        >
          Move to ${e.tier==="protected"?"unattended":"protected"}
        </button>
        <button
          class="danger"
          ?disabled=${this.busy||e.repos.length>0}
          title=${e.repos.length?"A repository uses it":""}
          @click=${()=>this.asking="delete"}
        >
          Delete
        </button>
      </div>`}
    </div>`}renderLost(e){return n`<p>
      ${this.status.recovery_made_at?"Enter your recovery code above. If you have none: ":""}
      ${e.kind==="ssh"?"Rotate the key, and put the new one in place of the old one in the deploy keys of the repository.":"Add the token once more, choose it for the repositories that use this one, and delete this one."}
    </p>`}renderFresh(e){const t=e.repos[0];return n`<div class="fresh">
      <b>This key is new</b>, and the git host does not know it yet.
      <ol>
        <li>Copy the public key.</li>
        <li>
          Add it to
          ${t?.keys_url?n`<a href=${t.keys_url} target="_blank" rel="noreferrer">the deploy keys of ${t.name}</a>`:"the deploy keys of its repository"}. It needs no write access.
        </li>
        <li>${t?"Check it here. Then remove the old one there.":"Add the extension, and choose this credential."}</li>
      </ol>
    </div>`}renderAsking(e){if(this.asking==="rename")return n`<form class="key" style="margin-top:12px" @submit=${s=>this.rename(s,e)}>
        <input name="label" required maxlength="120" aria-label="Label" .value=${e.label} />
        <button type="button" @click=${()=>this.asking=""}>Cancel</button>
        <button class="primary" type="submit" ?disabled=${this.busy}>Rename</button>
      </form>`;const t=this.asking==="rotate";return n`<div class="question" style="margin-top:12px; border:0">
      <div>
        ${t?e.lost?"Make a new key in place of the one that cannot be read?":"Make a new key? The present one is gone at once, and nothing can be fetched until the git host has the new one.":`Delete ${e.label}? Nobody can bring it back.`}
      </div>
      <div class="row">
        <button @click=${()=>this.asking=""}>Cancel</button>
        <button
          class=${t?"primary":"danger"}
          ?disabled=${this.busy}
          @click=${()=>t?this.rotate(e):this.deleteCredential(e)}
        >
          ${t?"Make a new key":"Delete"}
        </button>
      </div>
    </div>`}renderRecovery(){const{recovery_made_at:e,lost:t}=this.status,s=this.items.filter(a=>a.tier==="unattended").length;return this.code?n`<div class="card">
        <h3>Your recovery code</h3>
        <p>
          Keep it where you keep your passwords, and not only on this device. It is not shown again,
          and one that was made before does not work any more.
        </p>
        <p class="mono" style="font-size:1.1em;user-select:all">${this.code}</p>
        <div class="actions">
          <button @click=${()=>this.copyText("code",this.code)}>${this.copied==="code"?"Copied":"Copy"}</button>
          <button class="primary" @click=${()=>this.code=""}>I have saved it</button>
        </div>
      </div>`:t?n`<div class="card">
        <h3>${t} ${t===1?"credential cannot":"credentials cannot"} be read</h3>
        <p>
          This add-on was restored from a backup, and what it encrypts with is no part of one.
          ${e?`Enter the recovery code that was made on ${e}.`:"There is no recovery code, so each of them has to be renewed below."}
        </p>
        ${e?n`<form @submit=${this.onRecover}>
              <label><span>Recovery code</span><input name="code" required autocomplete="off" spellcheck="false" class="mono" /></label>
              <div class="actions"><button class="primary" type="submit" ?disabled=${this.busy}>Recover</button></div>
            </form>`:l}
      </div>`:s?n`<div class="card">
      <div class="row">
        <div class="grow">
          <h3>Recovery code</h3>
          <p class="hint" style="margin:0">
            ${e?`Made on ${e}. After a backup is restored, your credentials can be read again with it.`:"A backup does not contain what your credentials are encrypted with. With a recovery code they can be read again after one is restored. Without it, each of them has to be renewed."}
          </p>
        </div>
        ${e?l:n`<span class="pill warn">none yet</span>`}
        <button class=${e?"":"primary"} ?disabled=${this.busy} @click=${this.makeCode}>
          ${e?"Make a new one":"Make a recovery code"}
        </button>
      </div>
    </div>`:l}makeCode(){this.act(async()=>{this.code=(await p.vault.recoveryCode()).code},"")}onRecover(e){e.preventDefault();const t=String(new FormData(e.target).get("code")??"");this.act(()=>p.vault.recover(t),"Your credentials can be read again")}renderForm(){return n`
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
    `}renderSshFields(){return n`
      <label class="inline" style="margin-bottom:12px">
        <input
          type="checkbox"
          .checked=${this.importing}
          @change=${e=>this.importing=e.target.checked}
        />
        Paste an existing private key instead of generating one
      </label>
      ${this.importing?n`<label>
            <span>Private key, unencrypted OpenSSH or PEM</span>
            <textarea name="private_key" required placeholder="-----BEGIN OPENSSH PRIVATE KEY-----"></textarea>
          </label>`:n`<p class="hint">
            A fresh Ed25519 key is generated. Copy the public half into the repository's deploy keys.
          </p>`}
    `}renderTokenFields(){return n`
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
    `}go(e){this.dispatchEvent(new CustomEvent("go",{detail:e,bubbles:!0,composed:!0}))}async copyText(e,t){try{await navigator.clipboard.writeText(t),this.copied=e,setTimeout(()=>this.copied="",2e3)}catch{this.error="Clipboard access was refused, select the text manually"}}async act(e,t){this.busy=!0,this.error="",this.notice="",this.asking="";try{await e(),this.notice=t}catch(s){this.error=s instanceof b?s.message:String(s)}finally{await this.load(),this.busy=!1,this.dispatchEvent(new CustomEvent("credentials-changed",{bubbles:!0,composed:!0}))}}check(e){const t=e.filter(a=>!this.locked(a)&&!a.lost),s=t.flatMap(a=>a.repos);this.act(async()=>{const i=(await Promise.allSettled(s.map(r=>p.repos.refresh(r.id)))).filter(r=>r.status==="rejected").length;if(i)throw new Error(`${i} of ${s.length} could not be fetched`);t.some(r=>r.id===this.fresh)&&(this.fresh="")},s.length===1?`${s[0].name} can be fetched`:`All ${s.length} can be fetched`)}onCreate(e){e.preventDefault();const t=new FormData(e.target),s={kind:this.kind,label:String(t.get("label")??""),tier:String(t.get("tier")??"unattended")};if(this.kind==="ssh"&&this.importing&&(s.private_key=String(t.get("private_key")??"")),this.kind==="token"){s.token=String(t.get("token")??"");const a=String(t.get("username")??"").trim();a&&(s.username=a)}this.act(async()=>{const a=await p.credentials.create(s);this.adding=!1,this.search="",this.only="all",this.open=a.id,a.kind==="ssh"&&!s.private_key&&(this.fresh=a.id)},"Credential created")}rotate(e){this.act(async()=>{await p.credentials.rotate(e.id),this.fresh=e.id},"")}rename(e,t){e.preventDefault();const s=String(new FormData(e.target).get("label")??"").trim();this.act(()=>p.credentials.rename(t.id,s),"Renamed")}move(e){const t=e.tier==="protected"?"unattended":"protected";this.act(()=>p.credentials.setTier(e.id,t),`Moved to the ${t} tier`)}deleteCredential(e){this.act(()=>p.credentials.remove(e.id),"Credential deleted")}};k.styles=[A,S,I`
      .list {
        padding: 0;
        overflow: hidden;
      }
      .tools {
        padding: 12px 20px;
        border-bottom: 1px solid var(--psm-line);
      }
      .tools input {
        max-width: 340px;
      }
      .one {
        border-bottom: 1px solid var(--psm-line);
      }
      .one:last-child {
        border-bottom: 0;
      }
      button.head {
        display: flex;
        flex-wrap: wrap;
        gap: 4px 12px;
        align-items: center;
        width: 100%;
        padding: 10px 20px;
        border: 0;
        border-radius: 0;
        text-align: left;
        font-size: 14px;
      }
      button.head:hover,
      .one.open > button.head {
        background: color-mix(in srgb, var(--psm-accent) 6%, transparent);
      }
      .arrow {
        color: var(--psm-muted);
        transition: transform 120ms ease;
      }
      .open .arrow {
        transform: rotate(90deg);
      }
      .more {
        padding: 4px 20px 16px 20px;
      }
      .key {
        display: flex;
        gap: 8px;
        align-items: center;
      }
      .key input {
        font-family: ui-monospace, "Cascadia Code", Consolas, monospace;
        font-size: 12px;
      }
      .key button {
        white-space: nowrap;
      }
      .fresh {
        margin: 6px 0 14px;
        padding: 10px 14px;
        border-left: 3px solid var(--psm-warn);
        background: color-mix(in srgb, var(--psm-warn) 10%, transparent);
        font-size: 13px;
      }
      ol {
        margin: 6px 0 0;
        padding-left: 20px;
      }
      a {
        color: var(--psm-accent);
      }
      dl {
        margin: 12px 0 0;
      }
    `];P([v({attribute:!1})],k.prototype,"status",2);P([h()],k.prototype,"items",2);P([h()],k.prototype,"busy",2);P([h()],k.prototype,"error",2);P([h()],k.prototype,"notice",2);P([h()],k.prototype,"adding",2);P([h()],k.prototype,"kind",2);P([h()],k.prototype,"importing",2);P([h()],k.prototype,"copied",2);P([h()],k.prototype,"code",2);P([h()],k.prototype,"search",2);P([h()],k.prototype,"only",2);P([h()],k.prototype,"open",2);P([h()],k.prototype,"fresh",2);P([h()],k.prototype,"asking",2);k=P([y("psm-credentials-view")],k);const ye={ATTRIBUTE:1,PROPERTY:3,BOOLEAN_ATTRIBUTE:4},Ys=e=>(...t)=>({_$litDirective$:e,values:t});class Ks{constructor(t){}get _$AU(){return this._$AM._$AU}_$AT(t,s,a){this._$Ct=t,this._$AM=s,this._$Ci=a}_$AS(t,s){return this.update(t,s)}update(t,s){return this.render(...s)}}const Zs=e=>e.strings===void 0,Js={},Qs=(e,t=Js)=>e._$AH=t;const re=Ys(class extends Ks{constructor(e){if(super(e),e.type!==ye.PROPERTY&&e.type!==ye.ATTRIBUTE&&e.type!==ye.BOOLEAN_ATTRIBUTE)throw Error("The `live` directive is not allowed on child or event bindings");if(!Zs(e))throw Error("`live` bindings can only contain a single expression")}render(e){return e}update(e,[t]){if(t===Z||t===l)return t;const s=e.element,a=e.name;if(e.type===ye.PROPERTY){if(t===s[a])return Z}else if(e.type===ye.BOOLEAN_ATTRIBUTE){if(!!t===s.hasAttribute(a))return Z}else if(e.type===ye.ATTRIBUTE&&s.getAttribute(a)===t+"")return Z;return Qs(e),t}});var Xs=Object.defineProperty,ei=Object.getOwnPropertyDescriptor,ae=(e,t,s,a)=>{for(var i=a>1?void 0:a?ei(t,s):t,r=e.length-1,o;r>=0;r--)(o=e[r])&&(i=(a?o(t,s,i):o(i))||i);return a&&i&&Xs(t,s,i),i};const ti=[["none","None"],["list","Chosen"],["all","Everything"]],si=[["entity","entity"],["area","area"],["label","label"],["type","kind"]],Dt={scripts:[["starts","Only these scripts, scenes, automations and events","script.good_night or event:doorbell"]],secrets:[["secrets","Secrets, by their names in secrets.yaml","wifi_password"],["storage","What others have stored, by its name in .storage","core.area_registry"]],others:[["integrations","All of these extensions and integrations","mqtt"]],unreviewed:[["actions","Actions","camera.snapshot"],["calls","Functions","homeassistant.core:StateMachine.something_new"]],mqtt:[["topics","Only these topics, with + and # as MQTT has them","beeper/#"]],native:[["native","Packages, or “its own files” for those of the extension, or “in memory”","numpy"]],loads:[["loads","What stored data may call, by its place in Python","statistics.NormalDist"]]},Qe={scripts:"All scripts, scenes and automations, also those that you add later",secrets:"All of them, also those that you add later",mqtt:"All topics",internet:"The whole internet",lan:"All of your home network"},ii=/\.(bin|bmp|csv|db|flac|gif|gz|ico|jpe?g|log|mkv|mp[34]|ogg|pdf|pem|png|sqlite|tsv|txt|wav|webp|zip)$/i;let z=class extends w{constructor(){super(...arguments),this.who="",this.draft=ee(null),this.by="area",this.search="",this.sure=!1,this.wrong="",this.own=[]}open(e){return this.info=e.info,this.who=e.who,this.own=e.own,this.options=e.options,this.choices=e.choices,this.draft=ee(e.access),this.search=this.wrong="",this.sure=!1,this.dialog.showModal(),new Promise(t=>this.answer=t)}finish(e){this.dialog.close(),this.answer?.(e),this.answer=void 0}get strong(){return this.info?.group==="all"}render(){const e=this.info;return n`<dialog
      aria-label=${e?`${e.name}: ${this.who}`:"Permission"}
      @cancel=${t=>{t.preventDefault(),this.finish(null)}}
    >
      ${e?n`<div class="in">
            <div class="body">
              <h2>${e.name}: ${this.who}</h2>
              <p class="hint" style="margin:0 0 10px">
                ${e.what}.
                ${e.id==="see"?"What it may not see does not exist for it: no name, no history and no error.":e.id==="control"?"What it may control it can also see.":""}
              </p>
              ${e.warns?this.strong?n`<div class="danger-box"><p>${e.warns}</p></div>`:n`<div class="note">${e.warns}</div>`:l}
              ${this.renderChoice(e)}
              ${this.strong?n`<label class="inline" style="margin:14px 0 0">
                    <input
                      type="checkbox"
                      .checked=${re(this.sure)}
                      @change=${t=>this.sure=t.target.checked}
                    />
                    I trust this extension as much as Home Assistant itself
                  </label>`:l}
              ${this.wrong?n`<div class="banner bad" style="margin:12px 0 0">${this.wrong}</div>`:l}
            </div>
            <footer>
              <button class="danger" @click=${()=>this.save(!1)}>Allow none of it</button>
              <span class="grow"></span>
              <button @click=${()=>this.finish(null)}>Cancel</button>
              <button class="primary" ?disabled=${this.strong&&!this.sure} @click=${()=>this.save(!0)}>
                ${e.kind?"Save":"Allow"}
              </button>
            </footer>
          </div>`:l}
    </dialog>`}renderChoice(e){switch(e.kind){case"entities":return this.renderScope(e.id);case"hosts":return this.renderHosts(e.id);case"files":return this.renderFiles();case"devices":return n`<div class="checks" style="margin-top:12px">
          ${Object.entries(this.options.devices).map(([t,s])=>this.check(s,this.draft.devices.includes(t),a=>{this.draft.devices=We(this.draft.devices,t,a)}))}
        </div>`;case"names":case"topics":return this.renderLists(e.id);default:return l}}check(e,t,s){return n`<label>
      <input
        type="checkbox"
        .checked=${re(t)}
        @change=${a=>{s(a.target.checked),this.requestUpdate()}}
      />
      <span>${e}</span>
    </label>`}renderLists(e){const t=this.draft.permissions.includes(e),s=Dt[e].map(([a,i,r])=>this.renderList(i,this.draft.shares[a],r,this.known(a),o=>{this.draft.shares={...this.draft.shares,[a]:o}}));return Qe[e]?n`<fieldset style="border:0; padding:0; margin:12px 0 0">
      <label class="inline">
        <input type="radio" name="all" .checked=${re(!t)} @change=${()=>this.setAll(e,!1)} />
        Only what is listed
      </label>
      ${t?l:s}
      <label class="inline">
        <input type="radio" name="all" .checked=${re(t)} @change=${()=>this.setAll(e,!0)} />
        ${Qe[e]}
      </label>
    </fieldset>`:s}setAll(e,t){this.draft.permissions=We(this.draft.permissions,e,t),this.requestUpdate()}known(e){if(e==="starts")return(this.choices?.entities??[]).filter(t=>["script","scene","automation"].includes(t.type)).map(t=>t.id);if(e==="integrations"){const t=this.choices?.extensions.map(s=>s.id)??[];return[...new Set([...t,...this.options.names.integrations??[]])]}return this.options.names[e]??[]}renderList(e,t,s,a,i){const r=`known-${e.length}-${s.length}`,o=d=>{d.preventDefault();const c=d.currentTarget.elements.namedItem("name"),u=c.value.split(",").map(f=>f.trim()).filter(Boolean);i([...new Set([...t,...u])]),c.value="",this.requestUpdate()};return n`<div style="margin:12px 0">
      <h3 style="font-size:13px; margin-bottom:6px">${e}</h3>
      <div class="chips">
        ${t.map(d=>n`<span class="chip">${d}
            <button class="cross" aria-label="Remove ${d}" @click=${()=>{i(t.filter(c=>c!==d)),this.requestUpdate()}}>×</button></span>`)}
      </div>
      <form class="row" @submit=${o}>
        <input class="grow" name="name" list=${r} autocomplete="off" aria-label="Add to: ${e}" placeholder="for example ${s}" />
        <datalist id=${r}>${a.filter(d=>!t.includes(d)).map(d=>n`<option value=${d}></option>`)}</datalist>
        <button type="submit">Add</button>
      </form>
    </div>`}renderHosts(e){const t=this.draft.network,s=t[e],a=i=>{this.draft.network={...t,[e]:i},this.requestUpdate()};return n`<fieldset style="border:0; padding:0; margin:12px 0 0">
      <label class="inline">
        <input type="radio" name="all" .checked=${re(s!=="all")} @change=${()=>a("listed")} />
        Only these addresses
      </label>
      ${s==="all"?l:this.renderList("Names and addresses. This list is for the internet and for your home network",t.hosts,e==="internet"?"api.vendor.test or *.vendor.test":"192.0.2.10 or nas.local",[],i=>{this.draft.network={...this.draft.network,hosts:i,[e]:"listed"}})}
      <label class="inline">
        <input type="radio" name="all" .checked=${re(s==="all")} @change=${()=>a("all")} />
        ${Qe[e]}
      </label>
    </fieldset>`}renderFiles(){const e=this.draft.shares.files,t=a=>{this.draft.shares={...this.draft.shares,files:a},this.requestUpdate()},s=a=>{a.preventDefault();const i=a.currentTarget,r=new FormData(i),o=String(r.get("path")??"").trim();o&&(t([...e.filter(d=>d.path!==o),{path:o,write:r.get("write")==="on"}]),i.reset())};return n`
      <p class="hint" style="margin:12px 0 6px">
        It has a folder of its own for its files, always. This is about yours: from the folder of the
        configuration, such as <code>letters</code>, or whole, such as <code>/media/clips</code>.
      </p>
      ${e.map(a=>n`<div class="row part" style="padding:8px 0">
          <code class="grow">${a.path}</code>
          <select
            style="width:auto"
            aria-label="What it may do with ${a.path}"
            @change=${i=>t(e.map(r=>r===a?{...a,write:i.target.value==="w"}:r))}
          >
            <option value="r" ?selected=${!a.write}>read</option>
            <option value="w" ?selected=${a.write}>read and change</option>
          </select>
          <button class="small" @click=${()=>t(e.filter(i=>i!==a))}>Remove</button>
          ${a.write&&!a.path.startsWith("/media")&&!a.path.startsWith("/share")&&!ii.test(a.path)?n`<div class="note" style="flex:1 0 100%; margin:0">
                Home Assistant or an add-on may do what is in there. Whoever can change it
                <b>can do anything that Home Assistant can</b>.
              </div>`:l}
        </div>`)}
      <form class="row part" @submit=${s}>
        <input class="grow" name="path" aria-label="Path" placeholder="letters or /media/clips" autocomplete="off" />
        <label class="inline" style="margin:0"><input type="checkbox" name="write" /> to change as well</label>
        <button type="submit">Add</button>
      </form>
    `}renderScope(e){const t=this.draft[e],s=this.choices;if(!s)return n`<div class="banner warn">Home Assistant did not say which entities there are.</div>`;const a=Bs(t),i=zs(s,t,this.own),r=s.entities.filter(u=>!u.whose||!this.own.includes(u.whose)),o=r.filter(u=>i.has(u.id)).length,d=this.search.toLowerCase(),c=r.filter(u=>!d||`${u.id} ${u.name??""}`.toLowerCase().includes(d)).sort((u,f)=>Number(i.has(f.id))-Number(i.has(u.id))).slice(0,200);return n`
      <div class="part who" style="border:0">
        <div><b>Its own</b><div class="hint">What it brings along itself</div></div>
        <span class="pill ok">Always</span>
      </div>
      <div class="part who">
        <div>
          <b>Home Assistant's</b>
          <div class="hint">From built-in integrations, and your helpers</div>
        </div>
        ${this.sides(e,"ha")}
      </div>
      <div class="part">
        <div class="who">
          <div>
            <b>Other extensions'</b>
            <div class="hint">From everything else that was installed</div>
          </div>
          ${this.sides(e,"ext")}
        </div>
        ${t.ext==="list"?this.renderExtensions(e,t,s):l}
      </div>
      ${a?n`<div class="part">
            “Everything” includes entities that you add later. These kinds stay out unless you tick
            them:
            <div class="checks">
              ${Object.entries(this.options.kinds).map(([u,f])=>this.check(f,t.sens.includes(u),g=>this.setScope(e,{sens:We(t.sens,u,g)})))}
            </div>
          </div>`:l}
      <div class="part">
        <b>${a?"Exceptions and additions":"By area, label, kind or entity"}</b>
        <div class="chips" style="margin:8px 0">
          ${t.rules.filter(u=>u[1]!=="integration").map(u=>n`<span class="chip" style=${u[0]==="deny"?"border-color:var(--psm-bad)":""}>
                ${u[0]==="deny"?"never ":""}${u[1]==="entity"?"":`${u[1]==="type"?"kind":u[1]} `}${this.nameOf(u)}
                <button class="cross" aria-label="Remove" @click=${()=>this.setScope(e,{rules:t.rules.filter(f=>f!==u)})}>×</button>
              </span>`)}
        </div>
        ${this.renderAddRule(e,t,s)}
        <p class="hint" style="margin:6px 0 0">
          These go for both sides, unless one is set to “None”. “Never” always wins, also over
          “Everything”. A group counts only if all that are in it do.
        </p>
      </div>
      <div class="part">
        <div class="row">
          <b class="grow">That comes to ${o} of ${r.length} entities, besides its own</b>
          <input
            type="search"
            style="width:200px"
            placeholder="Search"
            aria-label="Search entities"
            .value=${this.search}
            @input=${u=>this.search=u.target.value}
          />
        </div>
        <div class="ents" tabindex="0">
          ${c.map(u=>n`<div class=${i.has(u.id)?"":"off"}>
              <span class="pill ${i.has(u.id)?"ok":"plain"}">
                ${i.has(u.id)?e==="see"?"sees":"controls":e==="see"?"hidden":"no"}
              </span>
              <code class="grow">${u.id}</code>
              <span class="hint">${u.name??""}</span>
            </div>`)}
        </div>
      </div>
    `}setScope(e,t){this.draft={...this.draft,[e]:{...this.draft[e],...t}}}sides(e,t){const s=this.draft[e][t];return n`<span class="seg" role="group" aria-label=${t==="ha"?"Home Assistant's":"Other extensions'"}>
      ${ti.map(([a,i])=>n`<button
          aria-pressed=${s===a?"true":"false"}
          @click=${()=>{const r=this.draft[e],o=t==="ext"&&a==="none";this.setScope(e,{[t]:a,rules:o?r.rules.filter(d=>d[1]!=="integration"||d[0]==="deny"):r.rules})}}
        >${i}</button>`)}
    </span>`}renderExtensions(e,t,s){const a=r=>s.entities.filter(o=>o.whose===r).length,i=s.extensions.filter(r=>!this.own.includes(r.id)&&r.id!=="psm_reloader");return i.length?n`<div class="checks" style="margin-top:8px">
      ${i.map(r=>{const o=t.rules.some(c=>c[0]==="allow"&&c[1]==="integration"&&c[2]===r.id),d=a(r.id);return this.check(n`${r.name} <span class="hint">${d} ${d===1?"entity":"entities"}</span>`,o,c=>{const u=t.rules.filter(f=>!(f[1]==="integration"&&f[2]===r.id));this.setScope(e,{rules:c?[...u,["allow","integration",r.id]]:u})})})}
    </div>`:n`<p class="hint" style="margin:8px 0 0">There are no others.</p>`}nameOf([,e,t]){return(e==="area"?this.choices?.areas:e==="label"?this.choices?.labels:void 0)?.find(a=>a.id===t)?.name??t}renderAddRule(e,t,s){const a=this.by==="area"?s.areas:this.by==="label"?s.labels:[...new Set(s.entities.map(r=>this.by==="entity"?r.id:r.type))].sort().map(r=>({id:r,name:r})),i=r=>{const o=this.renderRoot.querySelector("#value"),d=o.value.trim(),c=a.find(g=>g.id===d||g.name===d)?.id;if(!c){this.wrong=d?`There is no ${d}`:"Choose one first";return}this.wrong="";const u=t.rules.filter(g=>!(g[1]===this.by&&g[2]===c)),f=r==="allow"&&this.by!=="entity"&&t.ha==="none"&&t.ext==="none";this.setScope(e,{rules:[...u,[r,this.by,c]],...f?{ha:"list"}:{}}),o.value=""};return n`<div class="row">
      <select style="width:auto" aria-label="By" @change=${r=>this.by=r.target.value}>
        ${si.map(([r,o])=>n`<option value=${r} ?selected=${r===this.by}>${o}</option>`)}
      </select>
      <input id="value" class="grow" list="values" autocomplete="off" aria-label="Which" placeholder="Choose or type" />
      <datalist id="values">${a.map(r=>n`<option value=${r.name}></option>`)}</datalist>
      <button @click=${()=>i("allow")}>Allow</button>
      <button @click=${()=>i("deny")}>Never</button>
    </div>`}save(e){const t=this.info.id,s=this.draft;if(e)this.info.kind||(s.permissions=We(s.permissions,t,!0));else{s.permissions=s.permissions.filter(a=>a!==t),(t==="see"||t==="control")&&(s[t]={ha:"none",ext:"none",rules:[],sens:[]}),t==="see"&&(s.shares.hears=[]),(t==="internet"||t==="lan")&&(s.network[t]="none"),t==="devices"&&(s.devices=[]),t==="files"&&(s.shares.files=[]);for(const[a]of Dt[t]??[])s.shares[a]=[]}this.finish(s)}};z.styles=[A,S,me,I`
      .ents {
        max-height: 210px;
        overflow: auto;
        margin-top: 8px;
        border: 1px solid var(--psm-line);
        border-radius: 8px;
      }
      .ents > div {
        display: flex;
        gap: 10px;
        align-items: center;
        padding: 4px 10px;
        font-size: 13px;
      }
      .ents > div.off {
        opacity: 0.55;
      }
      .who {
        display: flex;
        flex-wrap: wrap;
        gap: 8px 16px;
        align-items: center;
        justify-content: space-between;
      }
    `];ae([h()],z.prototype,"info",2);ae([h()],z.prototype,"who",2);ae([h()],z.prototype,"draft",2);ae([h()],z.prototype,"by",2);ae([h()],z.prototype,"search",2);ae([h()],z.prototype,"sure",2);ae([h()],z.prototype,"wrong",2);ae([ue("dialog")],z.prototype,"dialog",2);z=ae([y("psm-access-dialog")],z);function We(e,t,s){const a=e.filter(i=>i!==t);return s?[...a,t]:a}var ai=Object.defineProperty,ni=Object.getOwnPropertyDescriptor,W=(e,t,s,a)=>{for(var i=a>1?void 0:a?ni(t,s):t,r=e.length-1,o;r>=0;r--)(o=e[r])&&(i=(a?o(t,s,i):o(i))||i);return a&&i&&ai(t,s,i),i};const ri=1500,oi={1:["bad","Serious, it says"],2:["warn","Look at this"],3:["plain","Worth knowing"],4:["plain","Worth knowing"]},li={yes:"",partly:"It is not quite sure.",no:"It says that this is a guess."},di={"talks-to-ai":"has text in it that is meant for an AI","hidden-text":"has text in it that cannot be seen",probe:"made the AI overlook something that was put there as a test"},Ie=e=>({file:e.data.file,line:e.range.start.line+1,column:e.range.start.character?e.range.start.character+1:null,why:e.message,package:e.data.package}),ci={"sends-out":["internet"],network:["lan"],controls:["control"],credentials:["files","secrets"],"runs-code":["commands"]};function Qt(e,t,s,a){const i=o=>s.some(d=>{const c=Ie(o);return d.file===c.file&&(d.package??null)===c.package&&d.line!==null&&d.line>=c.line-1&&d.line<=Math.max(o.range.end.line,c.line)+1}),r=e.filter(o=>o.severity<3&&(ci[o.code]?.includes(t)||i(o))).slice(0,3);return r.length?n`<div class="want">
    <span class="mark guessed">An AI's guess</span>
    ${r.map(o=>n`<div style="margin-top:4px" title=${o.data.details??""}>
        ${o.message}
        <button class="link mono" @click=${()=>a(Ie(o))}>${xe(Ie(o))}</button>
      </div>`)}
  </div>`:l}let ce=class extends w{constructor(){super(...arguments),this.rid="",this.ref="",this.error=""}connectedCallback(){super.connectedCallback(),this.load(!0)}disconnectedCallback(){super.disconnectedCallback(),window.clearTimeout(this.timer)}get state_(){return this.about?.progress?.state}async load(e=!1){window.clearTimeout(this.timer);try{if(this.settings??=await p.ai.settings(),!this.settings.url)return;this.about=await p.repos.ai(this.rid,this.ref),this.tell("ai-said",this.about.findings);const s=this.about.progress?this.state_==="waiting":this.about.looked_at<this.about.units;if(e&&this.settings.always&&s&&this.settings.can)return void this.begin();this.error=""}catch(s){this.error=s instanceof b?s.message:String(s)}(this.state_==="running"||this.state_==="waiting")&&this.isConnected&&(this.timer=window.setTimeout(()=>{this.load()},ri))}async begin(){this.error="";try{await p.repos.beginAi(this.rid,this.ref)}catch(e){this.error=e instanceof b?e.message:String(e);return}await this.load()}async pause(){await p.repos.pauseAi(this.rid,this.ref).catch(()=>{}),await this.load()}render(){const{settings:e,about:t}=this;if(!e)return l;if(!e.url)return n`<p class="hint" style="margin:0 2px 16px">
        A language model can read the code as well and say what it notices. Name a server for that on
        the Settings tab.
      </p>`;const s=this.state_==="running"||this.state_==="waiting",a=!!t&&t.units>0&&t.looked_at>=t.units;return n`<section class="card group">
      <header>
        <h2 class="grow">Porthole: what an AI says about it</h2>
        ${s?n`<button class="small" @click=${this.pause}>Pause</button>`:t&&!a&&t.units?n`<button class="small" ?disabled=${!e.can} @click=${this.begin}>
                ${this.state_==="paused"||t.looked_at?"Go on":"Have it read the code"}
              </button>`:l}
      </header>
      ${this.error?n`<div class="banner bad">${this.error}</div>`:l}
      ${e.can?l:n`<div class="banner warn">Node.js is missing here, which this needs.</div>`}
      ${t?this.renderProgress(t,s):l}
      ${t?.looked_at||t?.progress?.missed.length?this.renderWorth(t):l}
      ${t?.findings.map(i=>this.renderOne(i))}
      ${t?.looked_at?this.renderFiles(t):l}
    </section>`}renderProgress(e,t){const s=e.progress;if(s?.state==="failed")return n`<div class="banner bad">It stopped: ${s.why}</div>`;if(!t&&this.state_!=="paused")return e.looked_at?l:n`<p class="hint">
            ${e.units?n`${this.settings.model} would read ${e.units===1?"one piece":`${e.units} pieces`}
                  of code, ${e.lines} lines. The code goes to ${new URL(this.settings.url).host} for that.`:"There is no code in it to read."}
          </p>`;const a=s.units?Math.round(s.done/s.units*100):0;return n`<div style="margin:4px 0 12px">
      <div
        class="bar" role="progressbar" aria-label="Reading the code"
        aria-valuemin="0" aria-valuemax="100" aria-valuenow=${a}
      ><div style="width:${a}%"></div></div>
      <p class="hint" style="margin:6px 0 0" role="status">
        ${s.state==="paused"?`Paused after ${s.done} of ${s.units}.`:s.state==="waiting"?"Waiting for another review to end.":n`${s.done} of ${s.units||"…"} read.
                ${s.now.length?n`Now: <span class="mono">${s.now.join(", ")}</span>.`:l}
                ${s.findings?`${s.findings} noted so far.`:l}`}
      </p>
    </div>`}renderWorth(e){const t=e.files.filter(s=>s.doubts.length);return n`
      <p class="hint" style="margin:0 0 8px">
        It has read ${e.seen} of ${e.lines} lines${e.looked_at<e.units?`, ${e.looked_at} of ${e.units} pieces,`:""}
        and ${e.findings.length?`reports ${e.findings.length===1?"one thing":`${e.findings.length} things`}`:"has nothing to report"}.
        An AI can be wrong in both directions, and code can be written to mislead it. So nothing that it
        says takes anything back of what was found without it, and nothing here says that the code is safe.
      </p>
      ${t.length?n`<div class="banner bad">
            Do not rely on what it says about ${t.length===1?"this file":"these files"}:
            <ul style="margin:4px 0 0; padding-left:18px">
              ${t.map(s=>n`<li><span class="mono">${s.file}</span> ${s.doubts.map(a=>di[a]??a).join(", and ")}</li>`)}
            </ul>
          </div>`:l}
      ${e.progress?.missed.length?n`<div class="banner warn">
            It has said nothing about ${e.progress.missed.map((s,a)=>n`${a?", ":""}<span class="mono" title=${s.why}>${s.file}</span>`)}: ${e.progress.missed[0].why}
          </div>`:l}
      ${e.unread.length?n`<p class="hint">Cannot be read by it: ${e.unread.join(", ")}.</p>`:l}
    `}renderOne(e){const[t,s]=oi[e.severity];return n`<div class="perm">
      <div>
        <h3>${e.message}</h3>
        <p>${e.data.details} ${e.data.sure?li[e.data.sure]:l}</p>
        ${e.data.about_means?n`<p class="hint">About what was found without it: ${e.data.about_means}</p>`:l}
        <button class="link mono" @click=${()=>this.tell("show-code",Ie(e))}>
          ${xe(Ie(e))}
        </button>
      </div>
      <div class="act">
        <span class="mark guessed" title="It may be wrong">An AI's guess</span>
        <span class="pill ${t}">${s}</span>
      </div>
    </div>`}renderFiles(e){return n`<details style="margin-top:10px">
      <summary>What it says about each file</summary>
      ${e.files.map(t=>n`<div class="part">
          <span class="mono">${t.file}</span>
          <div>${t.summary}</div>
          ${t.unsure?n`<div class="hint">It could not tell: ${t.unsure}</div>`:l}
        </div>`)}
    </details>`}tell(e,t){this.dispatchEvent(new CustomEvent(e,{detail:t,bubbles:!0,composed:!0}))}};ce.styles=[A,S,me,I`
      .bar {
        height: 8px;
        border-radius: 4px;
        background: var(--psm-line);
        overflow: hidden;
      }
      .bar > div {
        height: 100%;
        background: var(--psm-accent);
        transition: width 0.4s;
      }
    `];W([v()],ce.prototype,"rid",2);W([v()],ce.prototype,"ref",2);W([h()],ce.prototype,"settings",2);W([h()],ce.prototype,"about",2);W([h()],ce.prototype,"error",2);ce=W([y("psm-ai")],ce);let he=class extends w{constructor(){super(...arguments),this.models=[],this.busy=!1,this.error="",this.notice=""}connectedCallback(){super.connectedCallback(),p.ai.settings().then(e=>this.kept=e).catch(()=>{})}render(){const e=this.kept;if(!e)return l;const t=e.thinking===null?"":e.thinking?"on":"off";return n`<div class="card">
      <h2>Porthole: an AI that reads the code</h2>
      <p class="hint">
        A language model can read the code of an extension before you install it, and say what it
        notices. It gets nothing but a way to read that code: it can change nothing, start nothing and
        look nothing up, and what it says approves nothing and takes nothing back. Any server works that
        speaks as OpenAI's does (<span class="mono">/v1/chat/completions</span>), also one of your own.
        The code goes to that server, also the code of your private repositories.
      </p>
      ${e.can?l:n`<div class="banner warn">
            This needs Node.js 22.19 or newer, which is not there. The app for Home Assistant brings it along.
          </div>`}
      ${this.error?n`<div class="banner bad">${this.error}</div>`:l}
      ${this.notice?n`<div class="banner ok">${this.notice}</div>`:l}
      <form @submit=${this.onSave}>
        <label>
          <span>Address</span>
          <input
            name="url" type="url" required autocomplete="off" spellcheck="false"
            placeholder="https://ai.example.com/v1" .value=${e.url??""}
          />
        </label>
        <div class="grid2">
          <label>
            <span>Key${e.has_key?" (one is kept; leave this empty to keep it)":", if it needs one"}</span>
            <input name="key" type="password" autocomplete="off" />
          </label>
          <label>
            <span>Model</span>
            ${this.models.length?n`<select name="model">
                  ${this.models.map(s=>n`<option ?selected=${s===e.model}>${s}</option>`)}
                </select>`:n`<input
                  name="model" autocomplete="off" spellcheck="false"
                  placeholder="the first that it serves" .value=${e.model??""}
                />`}
          </label>
        </div>
        <label>
          <span>Thinking before it answers</span>
          <select name="thinking">
            <option value="" ?selected=${t===""}>As the server has it</option>
            <option value="off" ?selected=${t==="off"}>Off, which is faster</option>
            <option value="on" ?selected=${t==="on"}>On</option>
          </select>
        </label>
        <label class="inline" style="margin:4px 0 0">
          <input name="always" type="checkbox" .checked=${e.always} />
          <span>Read everything that I am about to install, and every update that is found, without being asked</span>
        </label>
        <p class="hint" style="margin:2px 0 12px 24px">
          Automatic updates then wait until they have been read, and for you if something serious is
          noted, if a part could not be read, or if the server does not answer.
        </p>
        <div class="actions">
          <button class="primary" type="submit" ?disabled=${this.busy}>
            ${this.busy?"Asking the server…":"Save"}
          </button>
          <button type="button" ?disabled=${this.busy} @click=${this.onModels}>What does it serve?</button>
          ${e.url?n`<button type="button" class="danger" ?disabled=${this.busy} @click=${this.onForget}>Forget it</button>`:l}
        </div>
      </form>
    </div>`}get form(){return new FormData(this.renderRoot.querySelector("form"))}async does(e){this.busy=!0,this.error=this.notice="";try{await e()}catch(t){this.error=t instanceof b?t.message:String(t)}this.busy=!1}onModels(){const{form:e}=this;this.does(async()=>{const t=await p.ai.models(String(e.get("url")),String(e.get("key")));this.models=t.models,this.kept={...this.kept,url:String(e.get("url"))},this.notice=t.models.length?`It serves ${t.models.join(", ")}.`:"It serves nothing."})}onSave(e){e.preventDefault();const{form:t}=this,s=String(t.get("key")),a=String(t.get("thinking"));this.does(async()=>{this.kept=await p.ai.save({url:t.get("url"),model:t.get("model"),thinking:a?a==="on":null,always:t.has("always"),...s?{key:s}:{}}),this.notice=`Saved. ${this.kept.model} will be asked.`})}onForget(){this.does(async()=>{this.kept=await p.ai.save({url:""}),this.models=[]})}};he.styles=[A,S];W([h()],he.prototype,"kept",2);W([h()],he.prototype,"models",2);W([h()],he.prototype,"busy",2);W([h()],he.prototype,"error",2);W([h()],he.prototype,"notice",2);he=W([y("psm-ai-settings")],he);const hi=le`<path d="M2 2h5.5l6.5 6.5-5.5 5.5L2 7.5z"/><circle cx="5.2" cy="5.2" r="0.9"/>`,pi=le`<circle cx="4.5" cy="3.5" r="1.8"/><circle cx="4.5" cy="12.5" r="1.8"/><circle cx="11.5" cy="5" r="1.8"/><path d="M4.5 5.3v5.4M11.5 6.8c0 2.6-3 2.4-7 3.9"/>`;function Xt(e,t){const s=t?e.names[t]:void 0;if(!s)return[];const a=s.tags.slice(0,1).map(i=>({kind:"tag",name:i}));return s.behind?a.push({kind:"branch",name:s.behind.branch,behind:s.behind.by}):s.branches.length&&(e.follows||!a.length)&&a.push({kind:"branch",name:s.branches[0]}),a}const ui=e=>e.behind?`${e.name}, ${e.behind} behind`:e.name;function mi(e,t){const s=[`Commit ${e}`];if(t.tags.length&&s.push(`Tagged ${t.tags.join(", ")}`),t.branches.length&&s.push(`Newest commit of ${t.branches.join(", ")}`),t.behind){const{branch:a,by:i}=t.behind;s.push(`${a} has ${i===1?"one newer commit":`${i} newer commits`}`)}return s.join(`
`)}function de(e,t,s){const a=t?e.names[t]:void 0;return!t||!a?n`<span class="version">${s??""}</span>`:n`<span class="version" title=${mi(t,a)}>${Xt(e,t).map(i=>n`<span class="one"
        ><svg viewBox="0 0 16 16" role="img" aria-label=${i.kind}>${i.kind==="tag"?hi:pi}</svg
        ><span class="name">${i.name}</span>${i.behind?` ${i.behind} behind`:l}</span
      > `)}<span class="sha">${t.slice(0,7)}</span></span>`}function es(e,t,s){const a=Xt(e,t).map(ui);return!t||!a.length?s??"":`${a.join(", ")} (${t.slice(0,7)})`}function ts(e){if(e.ref_kind==="branch")return`Follows ${e.pinned_ref??e.follows??"the default branch"}`;if(!e.pinned)return"Follows releases";const t=e.installed_ref?e.names[e.installed_ref]:void 0;return e.pinned_ref===e.installed_ref||t?.tags.includes(e.pinned_ref??"")?"Pinned":`Pinned to ${e.pinned_label??e.pinned_ref}`}function ss(e){if(!e.installed)return l;const t=e.pinned?"It stays at this version until you say otherwise. Newer ones are only reported.":`${e.ref_kind==="branch"?"Each new commit of the branch":"Each new release"} is ${e.auto_update?"installed by itself":"offered as an update"}.`;return n`<span class="pill plain" title=${t}>${ts(e)}</span>`}var gi=Object.defineProperty,fi=Object.getOwnPropertyDescriptor,Ce=(e,t,s,a)=>{for(var i=a>1?void 0:a?fi(t,s):t,r=e.length-1,o;r>=0;r--)(o=e[r])&&(i=(a?o(t,s,i):o(i))||i);return a&&i&&gi(t,s,i),i};const Nt=7;function $i(e){return e==null?"not seen":e<1/24?"under an hour":e<2?`${Math.floor(e*24)} hours`:`${e.toFixed(1)} days`}function Mt(e,t){return!!e.min_age_days&&t.eligible===!1&&!t.exempt}function jt(e){const t=(e.replace(/^[vV]+/,"").match(/\d+/g)??[]).slice(0,4).map(Number);for(;t.length<4;)t.push(0);const s=/[-+._](alpha|beta|rc|dev|pre|snapshot)/i.test(e)?0:1;return[/^[vV]?\d/.test(e)?1:0,...t,s]}function Xe(e,t){if(e.kind!==t.kind)return e.kind==="tag"?-1:1;if(e.kind==="tag"){const s=jt(e.name),a=jt(t.name);for(let i=0;i<s.length;i++)if(s[i]!==a[i])return a[i]-s[i];return t.name.localeCompare(e.name)}return(t.since??t.first_seen??"").localeCompare(e.since??e.first_seen??"")}let be=class extends ie{constructor(){super(...arguments),this.credentials=[],this.refs=[],this.exceptionDraft=""}async load(){this.refs=await p.repos.refs(this.repo.id),this.dispatchEvent(new CustomEvent("changed",{bubbles:!0,composed:!0}))}render(){const e=this.repo,t=this.busy!=="";return n`
      ${this.renderSaid()} ${this.leaving?this.renderLeaving(e,this.leaving):l}
      ${this.renderDetails(e)}
      <div class="card">
        <div class="row">
          <span class="hint grow">Last checked ${Y(e.last_checked)}</span>
          <button ?disabled=${t} @click=${()=>this.refresh(e)}>Check for an update</button>
          ${e.installed?n`<button ?disabled=${t} @click=${()=>this.leave(e,!1)}>Uninstall</button>`:l}
          <button class="danger" ?disabled=${t} @click=${()=>this.leave(e,!0)}>Remove</button>
        </div>
      </div>
    `}renderDetails(e){const t=this.refs,s=t.filter(i=>i.kind==="branch"),a=e.ref_kind==="branch";return n`
      <div class="card">
        <dl>
          <dt>URL</dt><dd class="mono">${e.url}</dd>
          <dt>Installed</dt>
          <dd>${e.installed?de(e,e.installed_ref,e.installed_version):"nothing"}</dd>
          <dt>Tracking</dt><dd>${ts(e)}</dd>
          <dt>Last checked</dt><dd>${e.last_checked??"never"}</dd>
        </dl>

        <h4>Source</h4>
        <div class="grid2">
          <label>
            <span>Credential</span>
            <select @change=${i=>this.patch(e,{credential_id:i.target.value})}>
              <option value="" ?selected=${!e.credential_id}>none</option>
              ${this.credentials.map(i=>n`<option value=${i.id} ?selected=${i.id===e.credential_id}>
                  ${i.label}
                </option>`)}
            </select>
          </label>

          <label>
            <span>Release channel</span>
            <select
              @change=${i=>this.patch(e,{ref_kind:i.target.value,clear_pin:!0})}
            >
              <option value="tag" ?selected=${!a}>newest tag</option>
              <option value="branch" ?selected=${a}>rolling, follow a branch</option>
            </select>
          </label>
        </div>

        <h4>Version</h4>
        <div class="grid2">
          ${a?n`<label>
                <span>Branch to follow</span>
                <select
                  @change=${i=>this.patch(e,{pinned_ref:i.target.value})}
                >
                  <option value="">default branch</option>
                  ${s.map(i=>n`<option value=${i.name} ?selected=${i.name===e.pinned_ref}>
                      ${i.name}
                    </option>`)}
                </select>
              </label>`:n`<label>
                <span>Pin to a tag</span>
                <select
                  @change=${i=>{const r=i.target.value;this.patch(e,r?{pinned_ref:r}:{clear_pin:!0})}}
                >
                  <option value="" ?selected=${!e.pinned_ref}>track the newest</option>
                  ${e.pinned_ref&&!t.some(i=>i.kind==="tag"&&i.name===e.pinned_ref)?n`<option value=${e.pinned_ref} selected>
                        ${e.pinned_label??e.pinned_ref}
                      </option>`:l}
                  ${[...t].filter(i=>i.kind==="tag").sort(Xe).map(i=>n`<option value=${i.name} ?selected=${i.name===e.pinned_ref}>
                        ${i.name}${Mt(e,i)?` (held until ${Y(i.eligible_at)})`:""}
                      </option>`)}
                </select>
              </label>`}

          <label>
            <span>Install a specific ref now</span>
            <select @change=${i=>{const r=i.target.value;r&&this.go({page:"review",id:e.id,ref:r})}}>
              <option value="">choose a ref…</option>
              ${[...t].sort(Xe).map(i=>n`<option value=${i.name}>
                  ${i.name} (${i.kind}${Mt(e,i)?`, held until ${Y(i.eligible_at)}`:""})
                </option>`)}
            </select>
          </label>
        </div>

        ${a?n`<p class="hint" style="margin:0">
              A rolling repository updates whenever the branch moves, so the version shown is
              the branch and its head commit.
            </p>`:n`<form @submit=${i=>this.pinCommit(i,e)}>
              <label>
                <span>Or pin an exact commit</span>
                <div class="row" style="flex-wrap:nowrap">
                  <input class="grow mono" name="sha" placeholder="commit hash" autocomplete="off" />
                  <button type="submit" ?disabled=${this.busy!==""}>Pin</button>
                </div>
              </label>
            </form>`}
        ${e.pinned?n`<p class="hint" style="margin:0">
              Pinned to ${e.pinned_label??e.pinned_ref}. Automatic updates leave a pin
              alone; newer releases are still reported. Choose "track the newest" to move on.
            </p>`:l}

        <h4>Updates</h4>
        <label class="inline">
          <input
            type="checkbox"
            .checked=${e.auto_update}
            @change=${i=>this.patch(e,{auto_update:i.target.checked})}
          />
          Install updates automatically${e.pinned?" (not while pinned)":""}
        </label>
        ${e.category==="integration"?n`<label class="inline">
              <input
                type="checkbox"
                .checked=${e.hot_reload}
                @change=${i=>this.patch(e,{hot_reload:i.target.checked})}
              />
              Apply updates without restarting Home
              Assistant${e.isolation_active?"":", if the repository supports it"}
            </label>`:l}

        ${this.renderMinAge(e)} ${this.renderRefs(e,t)}
      </div>
    `}renderMinAge(e){const t=!!e.min_age_days;return n`
      <h4>Minimum release age</h4>
      <label class="inline">
        <input
          type="checkbox"
          .checked=${t}
          @change=${s=>this.patch(e,{min_age_days:s.target.checked?Nt:null})}
        />
        Only install releases public for at least
        <input
          type="number"
          min="1"
          max="3650"
          style="width:5em; padding:4px 8px"
          .value=${String(e.min_age_days??Nt)}
          ?disabled=${!t}
          @change=${s=>{const a=Number.parseInt(s.target.value,10);a>0&&this.patch(e,{min_age_days:a})}}
        />
        days
      </label>
      <p class="hint" style="margin:0">
        A compromised release is usually caught within days. Age counts from the host's release
        date, or from when this add-on first saw the commit, never from dates inside git, which
        anyone can write. Moving a tag starts its clock again. Applies to every install,
        including pins and refs installed by hand, and to the Python packages an integration
        brings along.
      </p>
      ${t||e.age_exceptions.length?this.renderExceptions(e):l}
    `}renderExceptions(e){return n`
      <h4>Exceptions</h4>
      ${e.age_exceptions.length?n`<div class="scroll"><table class="list">
            <tr><th>Commit</th><th>Note</th><th>Added</th><th></th></tr>
            ${e.age_exceptions.map(t=>n`<tr>
                <td class="mono" title=${t.sha}>${t.sha.slice(0,12)}</td>
                <td>${t.note??""}</td>
                <td>${Y(t.added_at)}</td>
                <td style="text-align:right">
                  <button class="small" @click=${()=>this.removeException(e,t.sha)}>
                    Remove
                  </button>
                </td>
              </tr>`)}
          </table></div>`:n`<p class="hint" style="margin:0 0 6px">
            None. An exception lets one exact commit in early, for an urgent fix.
          </p>`}
      <form class="row" style="margin-top:8px" @submit=${t=>this.addException(t,e)}>
        <input
          class="grow mono"
          name="sha"
          placeholder="full 40 character commit hash"
          autocomplete="off"
          .value=${this.exceptionDraft}
        />
        <input class="grow" name="note" placeholder="why, e.g. urgent security fix" />
        <button type="submit" ?disabled=${this.busy!==""}>Add exception</button>
      </form>
    `}renderRefs(e,t){if(!t.length)return l;const s=!!e.min_age_days;return n`
      <h4>Branches and tags</h4>
      <div class="scroll">
        <table class="list">
          <tr>
            <th>Ref</th><th>Commit</th><th>Public for</th>${s?n`<th>Minimum age</th>`:l}
          </tr>
          ${[...t].sort(Xe).map(a=>n`<tr>
              <td>${a.name} <span class="hint">${a.kind}</span></td>
              <td class="mono" style="white-space:nowrap" title=${a.sha}>${a.sha.slice(0,7)}</td>
              <td
                title=${a.source==="release"?`released ${Y(a.published_at)}`:`first seen ${Y(a.first_seen)}`}
              >
                ${$i(a.age_days)}${a.source==="release"?" (release)":""}
              </td>
              ${s?n`<td>
                    ${a.exempt?n`<span class="pill ok">exception</span>`:a.eligible?n`<span class="pill ok">old enough</span>`:n`<div class="row" style="gap:6px">
                            <span class="pill warn">until ${Y(a.eligible_at)}</span>
                            <button
                              class="small"
                              title="Fill in the exception form with this commit"
                              @click=${()=>this.exceptionDraft=a.sha}
                            >
                              Allow early…
                            </button>
                          </div>`}
                  </td>`:l}
            </tr>`)}
        </table>
      </div>
    `}refresh(e){this.act(e.id,()=>p.repos.refresh(e.id),`Checked ${e.slug}`)}async leave(e,t){if(e.category==="integration"&&e.installed){this.busy=e.id,this.error=this.notice="";try{const s=await p.repos.entries(e.id);if(s.entries.length){this.leaving={forget:t,found:s};return}}catch(s){this.error=`What is set up for ${e.slug} could not be found out, and nothing was removed: ${je(s)}`;return}finally{this.busy=""}}this.leaveNow(e,t,!1)}leaveNow(e,t,s){this.act(e.id,async()=>{const{modified:a}=t?await p.repos.remove(e.id,s):await p.repos.uninstall(e.id,s);if(a.length)throw new b(409,"Modified",`Locally modified files were left alone: ${a.join(", ")}`);this.leaving=void 0,t&&this.go({page:"list"})},`${t?"Removed":"Uninstalled"} ${e.slug}`)}renderLeaving(e,{forget:t,found:s}){const a=this.busy!=="",i=s.entries.map(r=>`${r.title}${r.entities?` (${r.entities} ${r.entities===1?"entity":"entities"})`:""}`);return n`
      <div class="card">
        <h3>${t?"Remove":"Uninstall"} ${e.slug}</h3>
        <p class="hint" style="margin:4px 0 0">It is set up in Home Assistant as ${i.join(", ")}.</p>
        <div class="grid2" style="margin-top:12px; gap:16px">
          <div>
            <h4 style="margin-top:0">Remove the code only</h4>
            <p class="hint" style="margin:0 0 10px">
              Settings, keys and passwords stay in Home Assistant, and so do its entities, which
              show as unavailable until it is installed again. It then goes on where it was.
            </p>
            <button class="primary" ?disabled=${a} @click=${()=>this.leaveNow(e,t,!1)}>
              Remove the code
            </button>
          </div>
          <div>
            <h4 style="margin-top:0">Remove what is set up as well</h4>
            <p class="hint" style="margin:0 0 10px">
              <b>Its settings, keys and passwords are gone after that</b>, and its devices and
              entities disappear.
              ${s.cleans_up?"It has a clean-up of its own, which runs then. What that deletes besides cannot be told from here.":"It has no clean-up of its own, so files that it has written stay."}
              What Home Assistant has recorded of them stays for as long as it keeps history, and
              their names and areas for 30 days, in case it is set up again.
            </p>
            <button class="danger" ?disabled=${a} @click=${()=>this.leaveNow(e,t,!0)}>
              Remove everything
            </button>
          </div>
        </div>
        <div class="actions">
          <button ?disabled=${a} @click=${()=>this.leaving=void 0}>Cancel</button>
        </div>
      </div>
    `}patch(e,t){this.act(e.id,()=>p.repos.patch(e.id,t),"Saved")}pinCommit(e,t){e.preventDefault();const s=e.target,a=String(new FormData(s).get("sha")??"").trim();a&&this.act(t.id,async()=>{const i=await p.repos.patch(t.id,{pinned_ref:a});return s.reset(),i},i=>`Pinned ${t.slug} to ${i.pinned_label??i.pinned_ref}`)}addException(e,t){e.preventDefault();const s=e.target,a=new FormData(s),i=String(a.get("sha")??"").trim(),r=String(a.get("note")??"").trim();i&&this.act(t.id,async()=>{await p.repos.addException(t.id,i,r),s.reset(),this.exceptionDraft=""},`Exception added: ${i.slice(0,12)} can be installed now`)}removeException(e,t){this.act(e.id,()=>p.repos.removeException(e.id,t),`Exception for ${t.slice(0,12)} removed`)}};Ce([v({attribute:!1})],be.prototype,"repo",2);Ce([v({attribute:!1})],be.prototype,"credentials",2);Ce([h()],be.prototype,"refs",2);Ce([h()],be.prototype,"exceptionDraft",2);Ce([h()],be.prototype,"leaving",2);be=Ce([y("psm-source-view")],be);var vi=Object.defineProperty,bi=Object.getOwnPropertyDescriptor,x=(e,t,s,a)=>{for(var i=a>1?void 0:a?bi(t,s):t,r=e.length-1,o;r>=0;r--)(o=e[r])&&(i=(a?o(t,s,i):o(i))||i);return a&&i&&vi(t,s,i),i};const wi=[["day","Day"],["week","Week"],["months","Two months"],["years","Two years"]];function we(e){return e==null?"–":`${e<9.95?e.toFixed(1):Math.round(e)}%`}function K(e){if(e==null)return"–";const t=e/1048576;return t>=999.5?`${(t/1024).toFixed(1)} GB`:`${t<9.95?t.toFixed(1):Math.round(t)} MB`}function is(e,t){const s=new Date(e*1e3);return t>=86400?s.toLocaleDateString(void 0,{dateStyle:"medium"}):s.toLocaleString(void 0,{weekday:"short",day:"numeric",month:"short",hour:"2-digit",minute:"2-digit"})}function yi(e,t){const s=[1,2,2.5,5,10],a=10**Math.floor(Math.log10(Math.max(e/t,1e-9)));return s.map(i=>i*a*t).find(i=>i>=e*.9999)??e}let B=class extends w{constructor(){super(...arguments),this.name="",this.which=1,this.format=we,this.unit=1,this.usual=null,this.at=null,this.width=600}connectedCallback(){super.connectedCallback(),this.watching=new ResizeObserver(([e])=>this.width=Math.max(260,e.contentRect.width)),this.watching.observe(this)}disconnectedCallback(){super.disconnectedCallback(),this.watching?.disconnect()}get points(){return this.over.points.filter(e=>e[this.which]!==null)}render(){const{over:e,width:t,which:s}=this,[a,i,r,o,d]=[54,8,8,104,20],c=this.points;if(!c.length)return n`<div class="head"><span class="hint">${this.name}</span></div>
        <p class="hint" style="margin:0">Nothing has been measured in this time.</p>`;const u=yi(Math.max(...c.map($=>$[s]),this.usual??0,this.unit),this.unit),f=$=>a+($-e.from)/(e.to-e.from)*(t-a-i),g=$=>r+o-$/u*o,C=this.at===null?void 0:ki(c,this.at),F=c[c.length-1],Q=C??F,Ue=[];for(const $ of c){const R=Ue[Ue.length-1];R&&$[0]-R[R.length-1][0]<e.span*2.5?R.push($):Ue.push([$])}const mt=$=>$.map((R,Ke)=>`${Ke?"L":"M"}${f(R[0]).toFixed(1)} ${g(R[s]).toFixed(1)}`).join("");return n`
      <div class="head">
        <span class="hint">${this.name}</span>
        <b>${this.format(Q[s])}</b>
        <span class="hint">${C?is(C[0],e.span):e.span<3600?"now":"the last of these"}</span>
        ${this.usual===null?l:n`<span class="hint">usually below ${this.format(this.usual)}</span>`}
      </div>
      <svg
        viewBox="0 0 ${t} ${r+o+d}" height=${r+o+d} role="img" tabindex="0"
        aria-label="${this.name}: ${this.format(F[s])}, at most ${this.format(Math.max(...c.map($=>$[s])))} in this time"
        @pointermove=${$=>{const R=$.currentTarget.getBoundingClientRect();this.tell(e.from+($.clientX-R.left-a)/(t-a-i)*(e.to-e.from))}}
        @pointerleave=${()=>this.tell(null)}
        @blur=${()=>this.tell(null)}
        @keydown=${$=>{const R={ArrowLeft:-1,ArrowRight:1}[$.key];if(!R)return;$.preventDefault();const Ke=c[Math.min(Math.max(c.indexOf(Q)+R,0),c.length-1)];this.tell(Ke[0])}}
      >
        ${[0,.5,1].map($=>le`<line class="grid" x1=${a} x2=${t-i} y1=${g(u*$)} y2=${g(u*$)}></line>
            <text x=${a-8} y=${g(u*$)+4} text-anchor="end">${this.format(u*$).replace(".0","")}</text>`)}
        ${xi(e,t<480?3:6).map(([$,R])=>le`<text x=${f($)} y=${r+o+15} text-anchor="middle">${R}</text>`)}
        ${this.usual===null?l:le`<line class="usual" x1=${a} x2=${t-i} y1=${g(this.usual)} y2=${g(this.usual)}></line>`}
        ${Ue.map($=>le`<path class="area" d="${mt($)}L${f($[$.length-1][0]).toFixed(1)} ${g(0)}L${f($[0][0]).toFixed(1)} ${g(0)}Z"></path>
            <path class="line" d=${mt($)}></path>`)}
        ${C?le`<line class="at" x1=${f(C[0])} x2=${f(C[0])} y1=${r} y2=${r+o}></line>`:l}
        <circle cx=${f(Q[0])} cy=${g(Q[s])} r="5"></circle>
      </svg>
    `}tell(e){this.dispatchEvent(new CustomEvent("at",{detail:e}))}};B.styles=[A,S,I`
      :host {
        display: block;
        margin: 0 0 18px;
      }
      .head {
        display: flex;
        flex-wrap: wrap;
        gap: 2px 12px;
        align-items: baseline;
        margin-bottom: 4px;
      }
      .head b {
        font-size: 18px;
        font-variant-numeric: tabular-nums;
      }
      svg {
        display: block;
        width: 100%;
        touch-action: pan-y;
        border-radius: 6px;
      }
      text {
        font: 11px system-ui, sans-serif;
        fill: var(--psm-muted);
      }
      .grid {
        stroke: var(--psm-line);
        stroke-width: 1;
      }
      .line {
        fill: none;
        stroke: var(--psm-accent);
        stroke-width: 2;
        stroke-linejoin: round;
        stroke-linecap: round;
      }
      .area {
        fill: var(--psm-accent);
        opacity: 0.1;
      }
      .usual {
        stroke: var(--psm-muted);
        stroke-width: 1.5;
        stroke-dasharray: 6 4;
      }
      .at {
        stroke: var(--psm-fg);
        stroke-width: 1;
        opacity: 0.5;
      }
      circle {
        fill: var(--psm-accent);
        stroke: var(--psm-card);
        stroke-width: 2;
      }
    `];x([v()],B.prototype,"name",2);x([v({attribute:!1})],B.prototype,"over",2);x([v({type:Number})],B.prototype,"which",2);x([v({attribute:!1})],B.prototype,"format",2);x([v({type:Number})],B.prototype,"unit",2);x([v({attribute:!1})],B.prototype,"usual",2);x([v({attribute:!1})],B.prototype,"at",2);x([h()],B.prototype,"width",2);B=x([y("psm-trend")],B);function ki(e,t){return e.reduce((s,a)=>Math.abs(a[0]-t)<Math.abs(s[0]-t)?a:s)}function xi(e,t){const s=e.to-e.from,a=s>200*86400,i=[],r=new Date(e.from*1e3);for(r.setMinutes(0,0,0),s>2*86400&&r.setHours(0),a&&r.setDate(1);r.getTime()/1e3<e.to;){const d=r.getTime()/1e3;if(d>e.from+s*.02&&d<e.to-s*.02){const c=a?r.toLocaleDateString(void 0,{month:"short",year:"2-digit"}):s>172800?r.toLocaleDateString(void 0,{day:"numeric",month:"short"}):r.toLocaleTimeString(void 0,{hour:"2-digit",minute:"2-digit"});i.push([d,c])}a?r.setMonth(r.getMonth()+1):s>2*86400?r.setDate(r.getDate()+1):r.setHours(r.getHours()+1)}const o=Math.ceil(i.length/t);return i.filter((d,c)=>c%o===0)}let se=class extends w{constructor(){super(...arguments),this.domains=[],this.over=new Map,this.range="week",this.at=null,this.error=""}connectedCallback(){super.connectedCallback(),this.load(),this.timer=window.setInterval(()=>{this.load()},6e4)}disconnectedCallback(){super.disconnectedCallback(),window.clearInterval(this.timer)}async load(){try{this.uses=await p.usage.about();const e=this.domains.filter(a=>this.uses.extensions[a]),t=this.range,s=await Promise.all(e.map(a=>p.usage.over(a,t)));if(t!==this.range)return;this.over=new Map(e.map((a,i)=>[a,s[i]])),this.error=""}catch(e){this.error=e instanceof b?e.message:String(e)}}render(){const e=this.domains.filter(t=>this.uses?.extensions[t]);return n`
      ${this.error?n`<div class="banner bad">${this.error}</div>`:l}
      ${this.uses&&!e.length?n`<div class="card empty">
            Nothing has been measured yet. That begins a few minutes after it is started, and takes the current
            helper (Settings tab).
          </div>`:e.map(t=>this.renderOne(t,this.uses.extensions[t],e.length>1))}
    `}renderOne(e,t,s){const a=this.over.get(e),i=this.uses.machine,r=(o,d,c,u,f)=>n`<psm-trend
        .name=${o} .over=${a} .which=${d} .format=${c} .unit=${u} .usual=${f} .at=${this.at}
        @at=${g=>this.at=g.detail}
      ></psm-trend>`;return n`<section class="card">
      <div class="row" style="margin-bottom:10px">
        <h2 class="grow">${s?t.name:"What it uses"}</h2>
        <div class="row" role="group" aria-label="Time" style="gap:4px">
          ${wi.map(([o,d])=>n`<button
              class="small" aria-pressed=${this.range===o}
              style=${this.range===o?"border-color:var(--psm-accent); color:var(--psm-accent)":""}
              @click=${()=>{this.range=o,this.at=null,this.load()}}
            >${d}</button>`)}
        </div>
      </div>
      ${t.unusual.map(o=>n`<div class="banner warn"><b>More than usual.</b> ${o.text}.</div>`)}
      ${a?n`
            ${r(`Processor, of one${i.processors?` out of ${i.processors}`:""}`,1,we,1,t.usual.cpu)}
            ${r("Memory",2,K,1048576,t.usual.memory)} ${r("Disk",3,K,1048576,null)}
            <p class="hint" style="margin:0">
              With all programs that it starts. The disk is its own folder, its Python packages, what it keeps in
              Home Assistant's storage and its temporary files${t.whole?"":", and there is more than was counted"}.
              Not counted is what it writes into folders that you share with it, and what its entities take in Home
              Assistant's database.
            </p>
            ${this.renderTable(a)}
          `:l}
    </section>`}renderTable(e){const t=[...e.points].reverse().slice(0,100);return n`<details style="margin-top:10px">
      <summary>As a table${e.points.length>t.length?", the last 100":""}</summary>
      <div class="scroll">
        <table class="list">
          <thead><tr><th>Time</th><th>Processor</th><th>Memory</th><th>Disk</th></tr></thead>
          <tbody>
            ${t.map(s=>n`<tr>
                <td>${is(s[0],e.span)}</td><td>${we(s[1])}</td><td>${K(s[2])}</td><td>${K(s[3])}</td>
              </tr>`)}
          </tbody>
        </table>
      </div>
    </details>`}};se.styles=[A,S];x([v({attribute:!1})],se.prototype,"domains",2);x([h()],se.prototype,"uses",2);x([h()],se.prototype,"over",2);x([h()],se.prototype,"range",2);x([h()],se.prototype,"at",2);x([h()],se.prototype,"error",2);se=x([y("psm-usage")],se);let qe=class extends w{render(){const e=Object.entries(this.uses?.extensions??{});if(!e.length)return l;const{machine:t}=this.uses,s=i=>{const r=e.map(([,o])=>i(o)).filter(o=>o!==null);return r.length?r.reduce((o,d)=>o+d,0):null},a=i=>i.unusual.length?1:0;return e.sort(([,i],[,r])=>a(r)-a(i)||(r.cpu??0)-(i.cpu??0)),n`<div class="card">
      <h2>What they use</h2>
      <p class="hint">
        Together ${we(s(i=>i.cpu))} of one processor${t.processors?` (there are ${t.processors})`:""},
        ${K(s(i=>i.memory))} of memory${t.memory?` out of ${K(t.memory)}`:""} and
        ${K(s(i=>i.disk))} on the disk${t.free?`, which has ${K(t.free)} free`:""}.
        Only of those that run in a process of their own.
      </p>
      <div class="wide">
        <table class="list">
          <thead>
            <tr>
              <th>Extension</th><th class="n">Processor</th><th class="n">Memory</th><th class="n">Disk</th>
              <th class="week">Processor, last 7 days</th>
            </tr>
          </thead>
          <tbody>
            ${e.map(([i,r])=>n`<tr>
                <td>
                  <button class="link" @click=${()=>this.open(i)}>${r.name}</button>
                  ${r.running?l:n`<span class="hint">not running</span>`}
                  ${r.unusual.map(o=>n`<div style="margin-top:2px"><span class="pill warn">More than usual</span>
                      <span class="hint">${o.text}</span></div>`)}
                </td>
                <td class="n">${we(r.cpu)}</td><td class="n">${K(r.memory)}</td><td class="n">${K(r.disk)}</td>
                <td class="week">${_i(r)}</td>
              </tr>`)}
          </tbody>
        </table>
      </div>
    </div>`}open(e){this.dispatchEvent(new CustomEvent("open-usage",{detail:e}))}};qe.styles=[A,S,I`
      .wide {
        overflow-x: auto;
      }
      td.n,
      th.n {
        text-align: right;
        font-variant-numeric: tabular-nums;
        white-space: nowrap;
      }
      polyline {
        fill: none;
        stroke: var(--psm-accent);
        stroke-width: 1.5;
        stroke-linejoin: round;
      }
      .now {
        fill: var(--psm-accent);
      }
      @media (max-width: 600px) {
        .week {
          display: none;
        }
      }
    `];x([v({attribute:!1})],qe.prototype,"uses",2);qe=x([y("psm-usage-table")],qe);function _i(e){const t=e.week.filter(d=>d[1]!==null);if(t.length<2)return n`<span class="hint">not known yet</span>`;const[s,a]=[t[0][0],t[t.length-1][0]],i=Math.max(...t.map(d=>d[1]),1),r=d=>3+(d-s)/(a-s)*134,o=d=>25-d/i*21;return n`<svg width="140" height="28" role="img" aria-label="At most ${we(i)} in the last 7 days">
    <title>At most ${we(i)}</title>
    ${le`<polyline points=${t.map(d=>`${r(d[0]).toFixed(1)},${o(d[1]).toFixed(1)}`).join(" ")}></polyline>
      <circle class="now" cx=${r(a)} cy=${o(t[t.length-1][1])} r="2.5"></circle>`}
  </svg>`}var Ai=Object.defineProperty,Si=Object.getOwnPropertyDescriptor,E=(e,t,s,a)=>{for(var i=a>1?void 0:a?Si(t,s):t,r=e.length-1,o;r>=0;r--)(o=e[r])&&(i=(a?o(t,s,i):o(i))||i);return a&&i&&Ai(t,s,i),i};const Ci={asking:0,allowed:1,denied:2,never:3};let _=class extends ie{constructor(){super(...arguments),this.rid="",this.ai=[],this.tab="permissions",this.said="",this.credentials=[],this.processes={},this.machines=[],this.events=[]}async load(){const e=await p.repos.list();if(this.repo=e.find(t=>t.id===this.rid),!this.repo)return this.go({page:"list"});this.options??=await p.access(),this.repo.installed&&await Promise.all([this.loadPermissions(),p.helper.status().then(t=>this.helper=t),p.repos.process(this.rid).then(t=>this.processes=t,()=>this.processes={}),p.machines.list().then(t=>this.machines=t.machines,()=>this.machines=[]),p.history().then(t=>this.events=t,()=>this.events=[])])}async loadPermissions(){this.one=await p.repos.permissions(this.rid),this.one.reading&&setTimeout(()=>{this.isConnected&&this.loadPermissions().catch(()=>{})},500)}connectedCallback(){super.connectedCallback(),this.notice=this.said,this.addEventListener("show-code",e=>{this.show(e.detail)}),this.addEventListener("ask-somebody",e=>{this.askSomebody(e.detail)}),this.addEventListener("changed",()=>{this.begin()})}show(e){return this.code.show(this.rid,e,this.repo?.installed_ref??void 0)}askSomebody(e){return this.code.ask(this.rid,this.repo?.installed_ref??void 0,e)}render(){const e=this.repo;if(!e||!this.options)return n`${this.renderSaid()}<div class="card"><div class="empty">Loading…</div></div>`;const t=[["permissions","Permissions"],["source","Source and versions"],...e.isolation_active?[["usage","What it uses"]]:[]];return n`
      <p style="margin:0 0 10px">
        <button class="link" @click=${()=>this.go({page:"list"})}>‹ All extensions</button>
      </p>
      ${this.renderSaid()} ${this.renderTop(e)}
      ${e.installed?n`<div class="row" role="tablist" style="margin:0 0 12px; border-bottom:1px solid var(--psm-line)">
            ${t.map(([s,a])=>n`<button
                role="tab"
                aria-selected=${this.tab===s?"true":"false"}
                style="border:0; border-radius:0; border-bottom:2px solid ${this.tab===s?"var(--psm-accent)":"transparent"}"
                @click=${()=>this.tab=s}
              >${a}</button>`)}
          </div>`:l}
      ${this.tab==="source"||!e.installed?n`<psm-source-view .repo=${e} .credentials=${this.credentials}></psm-source-view>`:this.tab==="usage"&&this.one?n`<psm-usage .domains=${this.one.domains}></psm-usage>`:this.renderPermissions(e)}
      <psm-access-dialog></psm-access-dialog><psm-code></psm-code>
    `}renderTop(e){const t=this.one,s=this.busy!=="",a=t?.how==="enforced"?Object.values(this.processes).map(i=>{const r=i.memory?`, ${Math.round(i.memory/1048576)} MB`:"";return`${i.running?"running":"not running"} in its own process${i.machine?` on ${i.machine}`:""}${r}`}).join("; "):t?.how==="declared"?"add-on":e.category==="integration"?"inside Home Assistant":e.category;return n`
      <div class="card">
        <div class="row">
          <div class="grow">
            <h2>${t?.name??e.name}</h2>
            <p class="hint" style="margin:0">
              ${e.slug} ·
              ${e.installed?n`${de(e,e.installed_ref,e.installed_version)} ${ss(e)}`:"not installed"}${a?` · ${a}`:""}
            </p>
          </div>
          ${e.installed?n`<span class="hint">
                  ${e.update_available?l:n`<b>Up to date</b>, `}${Jt(e)}
                </span>
                <button ?disabled=${s} @click=${this.checkAgain}>
                  ${this.busy==="check"?"Checking…":"Check again"}
                </button>`:this.renderDo(e)}
        </div>
        ${this.busy===e.id&&this.reading?n`<div style="margin-top:12px">${Re(this.reading)}</div>`:e.installed&&e.update_available?n`<div class="banner ok row" style="margin:12px 0 0">
                <span class="grow">
                  <b>Update available: ${de(e,e.available_ref,e.available_version)}</b>${e.pinned?`, and it is pinned to ${e.pinned_label??e.pinned_ref}`:""}
                  ${this.renderChangesLink(e)}
                </span>
                ${this.renderDo(e)}
              </div>`:l}
        ${t?n`<p style="margin:10px 0 0">${Kt(t)}</p>`:l}
        ${e.held_back?n`<p class="hint" style="margin:8px 0 0">
              ${de(e,e.held_back.sha,e.held_back.version)} is held back by the minimum release age until
              ${e.held_back.eligible_at?Y(e.held_back.eligible_at):"it is old enough"}.
              <button
                class="link"
                @click=${()=>this.go({page:"review",id:e.id,ref:e.held_back.sha??void 0})}
              >
                Look at it already
              </button>
              ${e.held_back.stands_out?.map(i=>n`<br /><span class="pill warn">!</span> ${i}`)}
            </p>`:l}
        ${e.last_error?n`<div class="banner bad" style="margin:10px 0 0">${e.last_error}</div>`:l}
        <label class="inline" style="margin:12px 0 0" title=${Yt}>
          <input
            type="checkbox"
            ?disabled=${s}
            .checked=${re(this.claim??!!e.own)}
            @change=${i=>this.setOwn(e,i.target.checked)}
          />
          This is my own extension
        </label>
        <p class="hint" style="margin:2px 0 0 26px">
          ${e.own?"Its updates install with one click. Nothing is asked, and it may do everything. The packages it brings along are still looked at.":"Then its updates install with one click, nothing is asked, and it may do everything."}
        </p>
      </div>
    `}renderDo(e){const t=this.busy!=="";return e.own?n`<button class="primary" ?disabled=${t} @click=${()=>this.updateNow(e)}>
        ${e.installed?"Update":"Install"}
      </button>`:n`<button
      class="primary"
      ?disabled=${t}
      @click=${()=>this.go({page:"review",id:e.id,ref:e.available_ref??void 0})}
    >
      ${e.installed?"Review update":"Review and install"}
    </button>`}renderChangesLink(e){if(e.host!=="github.com"||!e.installed_ref||!e.available_ref)return l;const t=`https://github.com/${e.owner}/${e.name}/compare/${e.installed_ref}...${e.available_ref}`;return n`<a href=${t} target="_blank" rel="noreferrer noopener">What has changed</a>`}checkAgain(){this.act("check",()=>p.repos.refresh(this.rid),e=>e.update_available?`There is an update: ${es(e,e.available_ref,e.available_version)}`:"There is nothing newer")}async setOwn(e,t){this.claim=t,await this.act("own",()=>p.repos.setOwn(e.id,t),({note:s})=>s??(t?"It is yours: updates install with one click":"It is treated like one of somebody else's again")),this.claim=void 0}renderPermissions(e){const t=this.one;if(!t)return n`<div class="card"><div class="empty">Loading…</div></div>`;if(t.own)return this.renderOwn(e,t);const s=t.permissions.filter(r=>r.state!=="never"||r.asking.length),a=t.permissions.filter(r=>!s.includes(r)),i=Oe(t);return n`
      ${t.reading?n`<div class="card">
            ${Re(t.reading)}
            <p class="hint" style="margin:6px 0 0">
              ${t.read?"Below is what is known so far.":"Nothing is known yet."} This is done once for each version.
            </p>
          </div>`:l}
      ${t.how==="none"?this.renderInside(e,t):l}
      ${i?n`<div class="banner" style="background:color-mix(in srgb, var(--psm-accent) 12%, transparent)">
            ${i===1?"One permission is waiting for you to decide. Until then it does not have it.":`${i} permissions are waiting for you to decide. Until then it does not have them.`}
          </div>`:l}
      ${this.options.groups.map(({id:r,title:o})=>{const d=s.filter(c=>te(this.options.permissions,c.id).group===r).sort((c,u)=>Lt(c)-Lt(u));return d.length?n`<section class="card group">
          <header><h2>${o}</h2></header>
          ${d.map(c=>this.renderEntry(t,c))}
        </section>`:l})}
      ${t.flags.length?n`<section class="card group">
            <header>
              <h2 class="grow">What stands out</h2>
              <button class="small" @click=${()=>this.askSomebody()}>Copy the whole report for an AI</button>
            </header>
            <p class="hint">
              This is about what no permission can hold: what it does with what it may have, over
              connections of its own, and in pages and cards. It is a guess, and code that wants to hide
              something can.
            </p>
            <psm-flags .flags=${t.flags}></psm-flags>
          </section>`:l}
      <psm-ai
        .rid=${this.rid}
        .ref=${e.installed_ref??""}
        @ai-said=${r=>this.ai=r.detail}
      ></psm-ai>
      ${this.renderBlocked(t)}
      ${t.how==="enforced"&&a.length?n`<details class="card">
            <summary>
              <b>Off, and never asked for: ${a.length===1?"1 permission":`${a.length} permissions`}</b>
            </summary>
            ${a.map(r=>this.renderEntry(t,r))}
          </details>`:l}
      ${e.category==="integration"?this.renderProcess(e):l} ${this.renderHistory(t)}
      <div class="card">
        <div class="row">
          <b class="grow">What the marks mean</b>
          ${t.flags.length?l:n`<button class="small" @click=${()=>this.askSomebody()}>Copy a report for an AI</button>`}
        </div>
        <dl style="margin-top:8px">
          ${["enforced","tried","guessed","declared","none"].map(r=>n`<dt>${_e(r)}</dt><dd>${tt[r][1]}</dd>`)}
        </dl>
      </div>
    `}renderOwn(e,t){const s=t.flags.map(a=>({...a,places:a.places.filter(i=>i.package)})).filter(a=>a.places.length);return n`
      <div class="card">
        <h3>It is yours</h3>
        <p>
          It may do everything that Home Assistant can${t.how==="enforced"?", in a process of its own: it can neither hold up nor bring down Home Assistant, and other extensions in processes of their own cannot get at it":", and runs inside it"}.
        </p>
        ${t.reading?Re(t.reading):l}
      </div>
      ${s.length?n`<section class="card group">
            <header><h2>What stands out in the packages that it brings along</h2></header>
            <psm-flags .flags=${s}></psm-flags>
          </section>`:l}
      ${Oe(t)?n`<section class="card group">
            <header><h2>It has tried this, which is the machine's and not Home Assistant's</h2></header>
            ${t.permissions.filter(a=>a.asking.length).map(a=>this.renderEntry(t,a))}
          </section>`:l}
      ${this.renderBlocked(t)} ${e.category==="integration"?this.renderProcess(e):l}
      ${this.renderHistory(t)}
    `}renderInside(e,t){if(e.category==="plugin")return n`<div class="danger-box">
        <h3>Nothing limits this card</h3>
        <p>
          It runs in the browser of whoever looks at it, and can do everything that they can: see and
          control all entities, change settings, and change the permissions here. What you see below is
          only what stands out in its code.
        </p>
      </div>`;if(e.category!=="integration"&&e.category!=="python_script"&&e.category!=="appdaemon")return l;const s=t.inside.length||t.note;return n`<div class="danger-box">
      <h3>Nothing limits this extension</h3>
      <p>
        It runs inside Home Assistant. It can read every password, control everything and run commands,
        whatever is set here.
        ${t.note?n`It does because ${t.note}. `:l}
        ${t.inside.length?n`It is made for that: ${t.inside.join(", ")}. `:l}
        What you see below is only what was read from its code.
      </p>
      ${e.category==="integration"&&this.helper?.isolates?n`<div class="actions">
            <button ?disabled=${this.busy!==""} @click=${()=>this.isolate(e,!0)}>
              ${s?"Try it in a process of its own…":"Move it to a process of its own…"}
            </button>
          </div>`:l}
    </div>`}renderEntry(e,t){const s=te(this.options.permissions,t.id),a=e.how==="enforced",i=this.busy!=="";return n`<div class="perm">
      <div>
        <h3>${s.name}</h3>
        <p class="hint">${s.what}</p>
        ${s.warns&&(t.state==="allowed"||t.asking.length)&&e.category!=="plugin"?n`<div class="note">${s.warns}</div>`:l}
        ${e.how==="declared"&&t.items.length?n`<p class="hint">${t.items.map(r=>r.text).join("; ")}</p>`:l}
        ${a&&t.state==="allowed"?n`<p class="hint">
              ${["see","control","scripts","mqtt","notify","assistant"].includes(t.id)?`Last used ${st(t.used)}`:l}
              ${t.items.some(r=>r.orders)?"It may change a file that Home Assistant takes orders from, and with that do anything that Home Assistant can.":l}
            </p>`:l}
        ${t.asking.length?this.renderAsking(e,t):l}
        ${Qt(this.ai,t.id,t.asking.flatMap(r=>r.places??[]),r=>{this.show(r)})}
      </div>
      <div class="act">
        ${_e(t.how)} ${Gt(t)}
        ${e.how==="none"?e.category==="plugin"?n`<span class="pill bad">Cannot be denied</span>`:n`<span class="pill bad">Cannot be denied</span>`:t.asking.length&&t.state!=="allowed"?n`<span class="pill ask">Asking</span>`:Vt(t)}
        ${a?n`<button class="small" ?disabled=${i} @click=${()=>this.edit(t)}>
              ${t.state==="allowed"?"Change…":"Allow…"}
            </button>`:l}
      </div>
    </div>`}renderAsking(e,t){const s=this.busy!=="",a=t.asking.filter(o=>o.how==="tried"),i=t.asking.filter(o=>o.how==="guessed"),r=(o,d)=>{if(!o.length)return l;const c=o.slice(0,8);return n`<div class="want">
        ${_e(d)}
        ${c.map(u=>n`<div style="margin-top:4px">
            ${it(u)}
            ${this.renderWanted(u)}
            ${ht(u.places,f=>{this.show(f)})}
          </div>`)}
        ${o.length>c.length?n`<div class="hint">and ${o.length-c.length} more</div>`:l}
        ${e.how==="enforced"?n`<div class="row">
              ${this.canAllow(o)?n`<button class="small primary" ?disabled=${s} @click=${()=>this.allow(t,o)}>
                    ${o.length===1?"Allow this":`Allow these ${o.length}`}
                  </button>`:l}
              <button class="small" ?disabled=${s} @click=${()=>this.edit(t)}>Choose…</button>
              <button class="small" ?disabled=${s} @click=${()=>this.refuse(o)}>Keep denied</button>
              ${d==="guessed"?n`<button class="small" @click=${()=>this.askSomebody(`want:${o[0].name}`)}>
                    Copy for an AI
                  </button>`:l}
            </div>`:l}
      </div>`};return n`${r(a,"tried")}${r(i,"guessed")}`}renderWanted(e){const t=(e.opens??"").toLowerCase(),s=(e.wanted??[]).filter(a=>!t.includes(a.toLowerCase()));return s.length?n`<div class="hint mono">${s.slice(0,4).join(", ")}</div>`:l}canAllow(e){return e.every(t=>t.allowed_by.secret!=="*")}renderBlocked(e){return e.blocked.length?n`<details class="card">
      <summary><b>Refused, and nothing allows it: ${e.blocked.length}</b></summary>
      <p class="hint" style="margin:8px 0">
        It reached for parts of Home Assistant that are no extension's business. If something of it does
        not work, this may be why, and it is something for whoever wrote it.
      </p>
      ${e.blocked.map(t=>n`<div class="mono hint">${t.wanted.join(", ")}</div>`)}
    </details>`:l}renderProcess(e){const t=this.busy!=="";return n`<section class="card group">
      <header><h2>Where it runs</h2></header>
      <label class="inline" style="margin:6px 0 0">
        <input
          type="checkbox"
          ?disabled=${t}
          .checked=${re(e.isolated)}
          @change=${s=>this.isolate(e,s.target.checked)}
        />
        In a process of its own (Airlock), which can neither hold up nor bring down Home Assistant
      </label>
      ${Object.values(this.processes).map(s=>n`
          ${s.ended?n`<p class="hint">Last ended ${st(s.ended.at)}: ${s.ended.why}</p>`:l}
          ${s.not_confined.length?n`<div class="banner warn" style="margin:8px 0 0">
                Not everything holds it here: ${s.not_confined.join("; ")}
              </div>`:l}
        `)}
      ${e.isolation_active&&this.machines.length?n`<label style="margin:12px 0 0">
            <span>On this machine</span>
            <select
              ?disabled=${t}
              @change=${s=>this.move(e,s.target.value||null)}
            >
              <option value="" ?selected=${!e.machine}>the one that Home Assistant is on</option>
              ${this.machines.map(s=>n`<option value=${s.name} ?selected=${s.name===e.machine}>
                  ${s.name}${s.problem?" (does not answer)":""}
                </option>`)}
            </select>
          </label>`:l}
    </section>`}renderHistory(e){const t=this.events.filter(s=>e.domains.includes(s.domain)).reverse();return t.length?n`<details class="card">
      <summary><b>History of its permissions: ${t.length}</b></summary>
      ${t.map(s=>n`<div class="part">
          <span class="hint">
            ${new Date(s.at*1e3).toLocaleString()}${s.by?` by ${s.by}`:""}${s.new?", new":""}
          </span>
          ${s.removed?n`<div>Removed</div>`:l}
          ${s.gained?.map(a=>n`<div>+ ${a}</div>`)}
          ${s.lost?.map(a=>n`<div class="hint">− ${a}</div>`)}
        </div>`)}
    </details>`:l}async edit(e,t=[]){const s=te(this.options.permissions,e.id),a=["entities","names"].includes(s.kind)?await p.choices().catch(()=>{}):void 0,i=await this.editor.open({info:s,who:this.one.name,own:this.one.domains,access:t.length?at(ee(this.repo.access),t):this.repo.access,options:this.options,choices:a});i&&await this.act(this.rid,async()=>{const{note:r}=await p.repos.setAccess(this.rid,i);return e.asking.length&&await p.repos.refuse(this.rid,e.asking.map(o=>o.name)),r},r=>r?`Saved, but ${r}`:"Saved, and it has started again with that")}allow(e,t){const s=te(this.options.permissions,e.id),a=t.some(i=>i.allowed_by.write&&i.opens?.includes("anything"));if(s.group==="all"||a||t.some(i=>Object.values(i.allowed_by).includes("*")))return void this.edit(e,t);this.act(this.rid,()=>p.repos.allow(this.rid,t.map(i=>i.allowed_by)),({note:i})=>i?`Saved, but ${i}`:"Allowed, and it has started again with that")}refuse(e){this.act(this.rid,()=>p.repos.refuse(this.rid,e.map(t=>t.name)),"It stays denied, and you are not asked again")}async isolate(e,t){if(t&&!e.access&&!e.own)return await this.act(e.id,()=>p.repos.patch(e.id,{isolated:t}),""),this.go({page:"review",id:e.id,ref:e.installed_ref??void 0});if(!t&&!e.own)return this.go({page:"review",id:e.id,ref:e.installed_ref??void 0,inside:!0});await this.act(e.id,async()=>(await p.repos.patch(e.id,{isolated:t}),await p.repos.install(e.id,e.installed_ref??void 0)),s=>ut(e,s))}move(e,t){this.act(e.id,()=>p.repos.setMachine(e.id,t),({note:s})=>s?`Saved, but ${s}`:`It runs on ${t??"this machine"} now`)}};E([v()],_.prototype,"rid",2);E([h()],_.prototype,"ai",2);E([v()],_.prototype,"tab",2);E([v()],_.prototype,"said",2);E([v({attribute:!1})],_.prototype,"credentials",2);E([h()],_.prototype,"repo",2);E([h()],_.prototype,"one",2);E([h()],_.prototype,"options",2);E([h()],_.prototype,"processes",2);E([h()],_.prototype,"machines",2);E([h()],_.prototype,"helper",2);E([h()],_.prototype,"events",2);E([ue("psm-access-dialog")],_.prototype,"editor",2);E([h()],_.prototype,"claim",2);E([ue("psm-code")],_.prototype,"code",2);_=E([y("psm-extension-view")],_);const Lt=e=>e.asking.length?0:Ci[e.state];var Ti=Object.defineProperty,Pi=Object.getOwnPropertyDescriptor,J=(e,t,s,a)=>{for(var i=a>1?void 0:a?Pi(t,s):t,r=e.length-1,o;r>=0;r--)(o=e[r])&&(i=(a?o(t,s,i):o(i))||i);return a&&i&&Ti(t,s,i),i};let U=class extends ie{constructor(){super(...arguments),this.permission="see",this.all=[],this.repos=[],this.events=[],this.search="",this.wanted="any",this.wide="any"}async load(){[this.options,this.all,this.repos,this.events]=await Promise.all([this.options??p.access(),p.permissions(),p.repos.list(),p.history().catch(()=>[])])}rows(e){return this.all.filter(t=>t.category!=="theme").map(t=>({one:t,entry:t.permissions.find(s=>s.id===e)}))}free(e){return e.how==="none"}render(){if(!this.options)return n`${this.renderSaid()}<div class="card"><div class="empty">Loading…</div></div>`;const e=te(this.options.permissions,this.permission);return n`
      ${this.renderSaid()}
      <select
        class="narrow"
        aria-label="Permission"
        @change=${t=>this.permission=t.target.value}
      >
        ${this.options.permissions.map(t=>n`<option value=${t.id} ?selected=${t.id===this.permission}>${t.name}</option>`)}
      </select>
      <div class="split">
        <aside class="card side">
          ${this.options.groups.map(t=>n`<h3>${t.title}</h3>
              ${this.options.permissions.filter(s=>s.group===t.id).map(s=>this.renderChoice(s.id,s.name))}`)}
        </aside>
        <div>
          <div class="card">
            <h2>${e.name}</h2>
            <p class="hint" style="margin:0">${e.what}</p>
            ${e.warns?n`<div class="note">${e.warns}</div>`:l}
            ${this.renderFilters()}
          </div>
          ${this.renderRows(e.id)}
        </div>
      </div>
      ${this.renderHistory()} <psm-access-dialog></psm-access-dialog>
    `}renderChoice(e,t){const s=this.rows(e),a=s.filter(r=>r.one.how==="enforced"&&r.entry.asking.length).length,i=s.filter(r=>this.free(r.one)||r.entry.state==="allowed").length;return n`<button
      aria-current=${e===this.permission?"true":"false"}
      @click=${()=>this.permission=e}
    >
      <span>${t}</span>
      <span class="row" style="gap:4px; flex-wrap:nowrap">
        ${a?n`<span class="pill ask" title="${a} asking">${a}</span>`:l}
        <span class="pill plain" title="${i} have it">${i}</span>
      </span>
    </button>`}renderFilters(){const e=(t,s,a)=>n`<option value=${s} ?selected=${t===s}>${a}</option>`;return n`<div class="row" style="margin-top:12px">
      <input
        class="grow"
        type="search"
        placeholder="Search extensions, addresses, entities"
        aria-label="Search"
        .value=${this.search}
        @input=${t=>this.search=t.target.value}
      />
      <select style="width:auto" aria-label="State" @change=${t=>this.wanted=t.target.value}>
        ${e(this.wanted,"any","Any state")} ${e(this.wanted,"allowed","Allowed")}
        ${e(this.wanted,"asking","Asking")} ${e(this.wanted,"denied","Denied")}
        ${e(this.wanted,"never","Never asked")}
      </select>
      <select style="width:auto" aria-label="How much" @change=${t=>this.wide=t.target.value}>
        ${e(this.wide,"any","Everything or a list")} ${e(this.wide,"wide","Everything")}
        ${e(this.wide,"list","A list")}
      </select>
    </div>`}fits({one:e,entry:t}){const s=[e.name,e.slug,...t.items.map(r=>r.text),...t.asking.map(it)];if(this.search&&!s.join(" ").toLowerCase().includes(this.search.toLowerCase()))return!1;const a=this.free(e),i=a||t.wide;return this.wide==="wide"&&!i||this.wide==="list"&&(i||!t.items.length)?!1:this.wanted==="any"?!0:this.wanted==="asking"?e.how==="enforced"&&t.asking.length>0:this.wanted===(a?"allowed":t.state)}renderRows(e){const t=this.rows(e).filter(r=>this.fits(r)),s=r=>this.free(r.one),a=r=>!s(r)&&r.one.how==="enforced"&&r.entry.asking.length>0,i=[["No limits",s],["Asking",a],["Allowed",r=>!s(r)&&!a(r)&&r.entry.state==="allowed"],["Denied",r=>!s(r)&&!a(r)&&r.entry.state==="denied"],["Never asked",r=>!s(r)&&!a(r)&&r.entry.state==="never"]];return t.length?i.map(([r,o])=>{const d=t.filter(o);return d.length?n`<section class="card group">
        <header><h2 class="grow">${r}</h2><span class="hint">${d.length}</span></header>
        ${d.map(c=>this.renderRow(c,e))}
      </section>`:l}):n`<div class="card"><div class="empty">Nothing fits this search.</div></div>`}renderRow({one:e,entry:t},s){const a=this.free(e),i=t.asking.slice(0,4).map(it).join("; ");return n`<div class="perm">
      <div>
        <button class="link" @click=${()=>this.go({page:"extension",id:e.id})}><b>${e.name}</b></button>
        <p class="hint" style="overflow-wrap:anywhere">
          ${a?e.category==="plugin"?"A card, so it can do what whoever looks at it can":"Runs inside Home Assistant, so it can do this without being asked":t.asking.length&&e.how==="enforced"?`Wants: ${i}`:t.items.length?t.items.map(pt).join(", "):e.slug}
        </p>
      </div>
      <div class="act">
        ${_e(a?"none":t.how)} ${a?n`<span class="pill wild">Everything</span>`:Gt(t)}
        ${a?n`<span class="pill bad">Cannot be denied</span>`:t.asking.length&&e.how==="enforced"&&t.state!=="allowed"?n`<span class="pill ask">Asking</span>`:Vt(t)}
        ${e.how==="enforced"?n`<button class="small" ?disabled=${this.busy!==""} @click=${()=>this.edit(e,s)}>
              ${t.state==="allowed"?"Change…":"Allow…"}
            </button>`:l}
      </div>
    </div>`}renderHistory(){const e=this.events.filter(t=>t.gained?.length).slice(-30).reverse();return e.length?n`<details class="card">
      <summary><b>When extensions were allowed more</b></summary>
      ${e.map(t=>n`<div class="part">
          <b>${t.name??t.domain}</b>
          <span class="hint">
            ${new Date(t.at*1e3).toLocaleString()}${t.by?` by ${t.by}`:""}${t.new?", new":""}
          </span>
          ${t.gained.map(s=>n`<div>+ ${s}</div>`)}
        </div>`)}
    </details>`:l}async edit(e,t){const s=te(this.options.permissions,t),a=["entities","names"].includes(s.kind)?await p.choices().catch(()=>{}):void 0,i=await this.editor.open({info:s,who:e.name,own:e.domains,access:this.repos.find(o=>o.id===e.id)?.access??null,options:this.options,choices:a});if(!i)return;const r=e.permissions.find(o=>o.id===t).asking.map(o=>o.name);await this.act(e.id,async()=>{const{note:o}=await p.repos.setAccess(e.id,i);return r.length&&await p.repos.refuse(e.id,r),o},o=>o?`Saved, but ${o}`:`Saved, and ${e.name} has started again with that`)}};U.styles=[A,S,me,I`
      .split {
        display: grid;
        grid-template-columns: 270px minmax(0, 1fr);
        gap: 12px;
        align-items: start;
      }
      .side {
        padding: 8px;
        position: sticky;
        top: 8px;
        max-height: calc(100vh - 16px);
        overflow: auto;
      }
      .side h3 {
        padding: 10px 8px 4px;
        font-size: 12px;
        color: var(--psm-muted);
      }
      .side button {
        display: flex;
        width: 100%;
        gap: 6px;
        align-items: center;
        justify-content: space-between;
        padding: 6px 8px;
        border: 0;
        text-align: left;
      }
      .side button[aria-current="true"] {
        background: color-mix(in srgb, var(--psm-accent) 16%, transparent);
        font-weight: 600;
      }
      select.narrow {
        display: none;
      }
      @media (max-width: 720px) {
        .split {
          grid-template-columns: 1fr;
        }
        .side {
          display: none;
        }
        select.narrow {
          display: block;
          margin-bottom: 10px;
        }
      }
    `];J([v()],U.prototype,"permission",2);J([h()],U.prototype,"all",2);J([h()],U.prototype,"repos",2);J([h()],U.prototype,"options",2);J([h()],U.prototype,"events",2);J([h()],U.prototype,"search",2);J([h()],U.prototype,"wanted",2);J([h()],U.prototype,"wide",2);J([ue("psm-access-dialog")],U.prototype,"editor",2);U=J([y("psm-permissions-view")],U);var Ei=Object.defineProperty,Oi=Object.getOwnPropertyDescriptor,ne=(e,t,s,a)=>{for(var i=a>1?void 0:a?Oi(t,s):t,r=e.length-1,o;r>=0;r--)(o=e[r])&&(i=(a?o(t,s,i):o(i))||i);return a&&i&&Ei(t,s,i),i};const Ri=[["","detect automatically"],["integration","integration"],["plugin","Lovelace card"],["theme","theme"],["python_script","python script"],["appdaemon","AppDaemon app"],["addon","Home Assistant add-on"]];let q=class extends ie{constructor(){super(...arguments),this.credentials=[],this.items=[],this.all=[],this.adding=!1,this.hacs=[],this.loaded=!1}async load(){this.items=await p.repos.list(),this.loaded=!0,await Promise.all([p.helper.status().then(e=>this.helper=e),p.usage.about().then(e=>this.uses=e,()=>{}),p.permissions().then(e=>this.all=e),p.hacs.list().then(e=>this.hacs=e.repositories.filter(t=>t.supported&&!t.ours))])}render(){const e=this.items.filter(o=>o.update_available).length,t=this.items.filter(o=>o.own&&o.update_available&&!o.pinned),s=this.items.filter(o=>o.last_checked).sort((o,d)=>o.last_checked<d.last_checked?1:-1)[0],a=this.all.filter(Oe).length,i=this.all.filter(o=>this.isFree(o)).length,r=[`${this.items.length} here`,e?`${e} with an update`:"",a?`${a} asking for something`:"",i?`${i} without limits`:""];return n`
      ${this.renderSaid()} ${this.renderUntried()}
      <div class="card">
        <div class="row">
          <div class="grow">
            <h2>Extensions</h2>
            <p class="hint" style="margin:0">${r.filter(Boolean).join(", ")}</p>
          </div>
          ${t.length>1?n`<button ?disabled=${this.busy!==""} @click=${()=>this.updateMine(t)}>
                Update my ${t.length}
              </button>`:l}
          <span class="hint">${s?Jt(s):""}</span>
          <button ?disabled=${this.busy!==""} @click=${this.checkAll}>
            ${this.busy==="all"?"Checking…":"Check for updates"}
          </button>
          <button class="primary" @click=${()=>this.adding=!this.adding}>
            ${this.adding?"Cancel":"Add extension"}
          </button>
        </div>
      </div>

      ${this.adding?this.renderAdd():l} ${this.renderWhose()}
      ${this.items.length===0&&!this.adding&&this.loaded?n`<div class="card"><div class="empty">Nothing here yet.</div></div>`:[...this.items].sort((o,d)=>this.weight(d)-this.weight(o)).map(o=>this.renderRow(o))}
      <psm-usage-table .uses=${this.uses} @open-usage=${o=>this.openUsage(o.detail)}></psm-usage-table>
      ${this.hacs.length?this.renderHacs():l}
    `}openUsage(e){const t=this.all.find(s=>s.domains.includes(e))?.id;t&&this.go({page:"extension",id:t,tab:"usage"})}isFree(e){return e?.how==="none"&&!e.own&&["integration","plugin","python_script","appdaemon"].includes(e.category)}weight(e){const t=this.all.find(s=>s.id===e.id);return(t?Oe(t)*10:0)+(e.update_available?5:0)+(this.isFree(t)?1:0)}renderRow(e){const t=this.all.find(i=>i.id===e.id),s=t?Oe(t):0,a=t?.flags.some(i=>["sign-in","psm","obfuscated"].includes(i.name));return n`<div class="row ext"><button class="ext" @click=${()=>this.go({page:"extension",id:e.id})}>
      <span class="grow" style="flex-basis:320px">
        <b>${t?.name??e.name}</b>
        <span class="hint" style="margin-left:6px">
          ${de(e,e.installed_ref,e.installed_version)}${e.update_available?n` → ${de(e,e.available_ref,e.available_version)}`:l}
        </span><br />
        <span class="hint">${t?Kt(t):e.installed?e.slug:`${e.slug}, not installed`}</span>
        ${e.last_error?n`<br /><span style="color:var(--psm-bad); font-size:13px">${e.last_error}</span>`:l}
      </span>
      ${this.isFree(t)?n`<span class="pill bad">
            ${t.category==="plugin"?"No limits: a card":"No limits: runs inside Home Assistant"}
          </span>`:l}
      ${a?n`<span class="pill warn">Suspicious code</span>`:l}
      ${t?.domains.some(i=>this.uses?.extensions[i]?.unusual.length)?n`<span class="pill warn">Uses more than usual</span>`:l}
      ${s?n`<span class="pill ask">${s} to decide</span>`:l}
      ${e.own?n`<span class="pill plain">Yours</span>`:l}
      ${ss(e)}
      ${e.held_back?n`<span class="pill ${e.held_back.stands_out?.length?"warn":"plain"}">
            ${es(e,e.held_back.sha,e.held_back.version)} held back${e.held_back.stands_out?.length?", something stands out":""}
          </span>`:l}
      ${e.category==="addon"?n`<span class="pill plain">Add-on</span>`:l}
    </button>
    <div class="does">${this.renderDoes(e)}</div></div>`}renderDoes(e){const t=()=>this.go({page:"review",id:e.id,ref:e.available_ref??void 0});return this.busy===e.id?n`<div style="width:240px; max-width:100%">
        ${Re(this.reading??{doing:"Getting its code",done:0,of:0})}
      </div>`:e.installed?e.update_available?e.own?n`<button class="small primary" ?disabled=${this.busy!==""} @click=${()=>this.updateNow(e)}>Update</button>`:n`<button class="small" @click=${t}>Review update</button>`:n`<span class="hint">Up to date</span>`:e.own?n`<button class="small primary" ?disabled=${this.busy!==""} @click=${()=>this.updateNow(e)}>Install</button>`:n`<button class="small" @click=${t}>Review and install</button>`}renderWhose(){const e=this.items.filter(s=>s.own===null&&s.credential_id);if(!e.length)return l;const t=s=>this.act("whose",async()=>{const a=[];for(const i of e){const{note:r}=await p.repos.setOwn(i.id,s);r&&a.push(`${i.name}: ${r}`)}return a},a=>a.join(". ")||(s?"They update with one click from now on, and nothing is asked.":"They stay as they are."));return n`<div class="card">
      <h3>${e.length===1?"Is this your own extension?":"Are these your own extensions?"}</h3>
      <p>${e.map(s=>s.name).join(", ")}</p>
      <p class="hint">
        ${Yt}
      </p>
      <div class="actions">
        <button ?disabled=${this.busy!==""} @click=${()=>t(!1)}>No</button>
        <button class="primary" ?disabled=${this.busy!==""} @click=${()=>t(!0)}>
          ${this.busy==="whose"?"Working…":e.length===1?"Yes, it is mine":"Yes, they are mine"}
        </button>
      </div>
    </div>`}async updateMine(e){for(const t of e)if(await this.updateNow(t),this.error)return;this.notice=`Updated ${e.map(t=>t.name).join(", ")}`}renderUntried(){const e=this.helper?.untried,t=this.items.filter(s=>s.isolation_active).length;return!e||!t?l:n`<div class="banner warn">
      Home Assistant ${e} is on offer, and this version of the Private Source Manager was not
      made for it yet.
      ${t===1?"One integration here runs in a process of its own":`${t} integrations here run in processes of their own`},
      and may be refused something that is new in it. If you can wait, look for an update of this
      add-on first.
    </div>`}renderAdd(){return n`
      <div class="card">
        <h3>Add an extension</h3>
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
                ${this.credentials.map(e=>n`<option value=${e.id}>${e.label} (${e.kind}, ${e.tier})</option>`)}
              </select>
            </label>
            <label>
              <span>Category</span>
              <select name="category">
                ${Ri.map(([e,t])=>n`<option value=${e}>${t}</option>`)}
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
          <label class="inline" style="margin-bottom:6px">
            <input type="checkbox" name="own" />
            It is my own: its updates install with one click, and it may do everything
          </label>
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
    `}renderHacs(){return n`
      <div class="card">
        <h3>Installed by HACS</h3>
        <p class="hint">
          Taking one over changes nothing about it: the same files at the same version stay where
          they are. From then on its updates come from here, with everything that goes with that,
          and HACS lets go of it.
        </p>
        <div class="scroll">
          <table class="list">
            ${this.hacs.map(e=>n`<tr>
                <td>${e.full_name} <span class="hint">${e.category}</span></td>
                <td>${e.version??""}</td>
                <td style="text-align:right">
                  <button class="small" ?disabled=${this.busy!==""} @click=${()=>this.takeOver([e])}>
                    Take over
                  </button>
                </td>
              </tr>`)}
          </table>
        </div>
        ${this.hacs.length>1?n`<div class="actions">
              <button ?disabled=${this.busy!==""} @click=${()=>this.takeOver(this.hacs)}>
                Take over all ${this.hacs.length}
              </button>
            </div>`:l}
      </div>
    `}onAdd(e){e.preventDefault();const t=new FormData(e.target),s={url:String(t.get("url")??"").trim(),credential_id:String(t.get("credential_id")??"")||null,category:String(t.get("category")??"")||null,ref_kind:String(t.get("ref_kind")??"tag"),pinned_ref:String(t.get("pinned_ref")??"").trim()||null,auto_update:t.get("auto_update")==="on",own:t.get("own")==="on"?!0:null};this.act("add",async()=>{const{id:a,own:i}=await p.repos.add(s);this.adding=!1,i||this.go({page:"review",id:a})},"Added")}takeOver(e){this.act("hacs",async()=>{const t=[];for(const s of e)try{const{modified:a,note:i}=await p.hacs.takeOver(s.id);a.length&&t.push(`${s.full_name} has files that were changed by hand, and the next update replaces them: ${a.join(", ")}`),i&&t.push(i)}catch(a){t.push(`${s.full_name}: ${je(a)}`)}return t},t=>t.join(". ")||`Took over ${e.map(s=>s.full_name).join(", ")}`)}checkAll(){this.act("all",()=>p.updates.check(),e=>{const t=e.held_back?.length??0;return`Checked ${e.checked}, ${e.updates.length} with updates${t?`, ${t} held back by minimum age`:""}${e.reading?.length?`, ${e.reading.length} being read by an AI before they are installed`:""}${Object.keys(e.asking??{}).length?`, ${Object.keys(e.asking??{}).length} asking for more`:""}${e.skipped_locked?`, ${e.skipped_locked} skipped while locked`:""}`})}};q.styles=[A,S,me,I`
      .row.ext {
        margin-bottom: 8px;
        padding: 0 18px 0 0;
        border: 1px solid var(--psm-line);
        border-radius: var(--psm-radius);
        background: var(--psm-card);
        flex-wrap: nowrap;
      }
      button.ext {
        display: flex;
        flex: 1;
        flex-wrap: wrap;
        gap: 8px 14px;
        align-items: center;
        min-width: 0;
        padding: 13px 0 13px 18px;
        border: 0;
        background: none;
        text-align: left;
        font-size: 14px;
      }
      .does {
        flex: none;
        text-align: right;
      }
      @media (max-width: 560px) {
        .row.ext {
          flex-wrap: wrap;
          padding: 0;
        }
        .does {
          flex: 1 1 100%;
          padding: 0 18px 13px;
          text-align: left;
        }
      }
    `];ne([v({attribute:!1})],q.prototype,"credentials",2);ne([h()],q.prototype,"items",2);ne([h()],q.prototype,"all",2);ne([h()],q.prototype,"adding",2);ne([h()],q.prototype,"hacs",2);ne([h()],q.prototype,"helper",2);ne([h()],q.prototype,"uses",2);ne([h()],q.prototype,"loaded",2);q=ne([y("psm-repos-view")],q);var Ii=Object.defineProperty,Hi=Object.getOwnPropertyDescriptor,O=(e,t,s,a)=>{for(var i=a>1?void 0:a?Hi(t,s):t,r=e.length-1,o;r>=0;r--)(o=e[r])&&(i=(a?o(t,s,i):o(i))||i);return a&&i&&Ii(t,s,i),i};let T=class extends ie{constructor(){super(...arguments),this.rid="",this.ai=[],this.inside=!1,this.said="",this.choice={},this.draft=ee(null),this.sure=!1}async load(){if(this.repo=(await p.repos.list()).find(e=>e.id===this.rid),!this.repo)return this.go({page:"list"});this.options??=await p.access(),this.helper=await p.helper.status(),!this.review&&(this.review=await p.repos.review(this.rid,this.ref,e=>this.reading=e),this.draft=ee(this.repo.access))}connectedCallback(){super.connectedCallback(),this.addEventListener("show-code",e=>{this.show(e.detail)}),this.addEventListener("ask-somebody",e=>{this.askSomebody(e.detail)})}show(e){return this.code.show(this.rid,e,this.review?.sha)}askSomebody(e){return this.code.ask(this.rid,this.review?.sha,e)}get held(){return this.repo?.category==="integration"&&!!this.helper?.isolates&&this.repo.isolated&&!this.inside}groups(){const e=[];for(const t of this.review?.decisions??[]){const s=e.find(a=>a.id===t.id);s?s.asks.push(t):e.push({id:t.id,asks:[t]})}return e}render(){const{repo:e,review:t,options:s}=this,a=n`<p style="margin:0 0 10px">
      <button class="link" @click=${()=>this.leave()}>‹ Back</button>
    </p>`;if(!e||!t||!s)return n`${a}${this.renderSaid()}
        ${this.error?l:n`<div class="card">
              <p>Reading its code, without running any of it. This is done once for each version.</p>
              ${Re(this.reading??{doing:"Getting its code",done:0,of:0})}
            </div>`}`;const i=this.held?this.groups():[],r=i.filter(g=>!this.choice[g.id]).length,o=i.filter(g=>this.choice[g.id]==="deny").length,d=e.installed_ref===t.sha,c={follows:e.follows,names:t.names},u=e.held_back?.sha===t.sha?e.held_back.eligible_at:null,f=d?this.inside?"Run it inside":"Move it":e.installed?"Update":"Install";return n`
      ${a} ${this.renderSaid()}
      ${this.said?n`<div class="banner warn">${this.said}</div>`:l}
      <div class="card">
        <div class="row">
          <div class="grow">
            <h2>
              ${t.early?"Held back:":d?this.inside?"Run inside Home Assistant:":"A process of its own:":f}
              ${e.name}
            </h2>
            <p class="hint" style="margin:0">
              ${e.slug} ·
              ${t.installed?n`${de(c,e.installed_ref,t.installed)} → `:l}${de(c,t.sha,t.version)}
            </p>
          </div>
          <button @click=${()=>this.askSomebody()}>Copy the whole report for an AI</button>
        </div>
        ${t.early?n`<p style="margin:10px 0 0">
              The minimum release age holds it back until ${u?Y(u):"it is old enough"}. This is what
              was found in it so far. It is read once more before it is installed, for a package that it brings
              along may have been withdrawn by then.
            </p>`:this.held?n`<p style="margin:10px 0 0">
              ${e.own?"It is your own, so there is nothing to decide.":i.length?e.access?`${i.length===1?"One thing is new and needs":`${i.length} things are new and need`} a decision. The rest stays as you have it.`:"It gets a process of its own. It always has its own entities, and has nothing else until you allow it.":e.access?"It wants nothing that you have not decided on already.":"Nothing in its code points to anything that would have to be allowed."}
            </p>`:l}
      </div>
      ${this.held||t.early?l:this.renderNoLimits(e,t)}
      ${this.held&&t.changes.length?this.renderChanges(t):l}
      ${this.held&&t.inside.length?n`<div class="banner warn">
            It uses something that only works inside Home Assistant (${t.inside.map(g=>g.name).join(", ")}).
            In a process of its own some of it will not work.
          </div>`:l}
      ${i.length?n`<section class="card group">
            <header><h2>${t.early?"What there will be to decide":"To decide"}</h2></header>
            ${i.map(g=>this.renderGroup(g))}
          </section>`:l}
      ${this.renderFlags(t)}
      ${this.needsTrust(e)?n`<psm-ai
            .rid=${this.rid}
            .ref=${this.ref}
            @ai-said=${g=>this.ai=g.detail}
          ></psm-ai>`:l}
      ${this.renderWhatElse(t)} ${this.renderRights(t)}
      ${t.early?l:n`<div class="card">
        <div class="row">
          <p class="grow hint" style="margin:0">
            ${r?`${r} still to decide.`:o?`${o} denied. Some of it may not work, and you can change that at any time.`:i.length?"All decided.":l}
          </p>
          <button ?disabled=${this.busy!==""} @click=${()=>this.leave()}>Not now</button>
          <button
            class="primary"
            ?disabled=${this.busy!==""||r>0||!this.held&&this.needsTrust(e)&&!this.sure&&!e.own}
            @click=${()=>this.install(e)}
          >
            ${this.busy?"Working…":f}
          </button>
        </div>
      </div>`}
      <psm-access-dialog></psm-access-dialog><psm-code></psm-code>
    `}leave(){this.go(this.repo?.installed?{page:"extension",id:this.rid}:{page:"list"})}needsTrust(e){return["integration","plugin","python_script","appdaemon"].includes(e.category)}renderNoLimits(e,t){if(!this.needsTrust(e)||e.own)return l;const s=e.category==="plugin",a=e.category==="integration"&&!this.helper?.isolates;return n`<div class="danger-box">
      <h3>Nothing will limit ${s?"this card":"this extension"}</h3>
      <p>
        ${s?"It runs in the browser of whoever looks at it, and can do everything that they can: see and control all entities, change settings, and change the permissions here.":"It will run inside Home Assistant. It can read every password, control everything and run commands."}
        ${a?n`<br />To run it in a process of its own takes the current helper. Install or update that on the
              Settings tab first.`:l}
        ${t.flags.length?"Look at what stands out in its code below.":"What was read from its code is below."}
      </p>
      <label class="inline" style="margin:12px 0 0">
        <input type="checkbox" @change=${i=>this.sure=i.target.checked} />
        I trust it as much as Home Assistant itself
      </label>
    </div>`}renderChanges(e){return n`<div class="banner warn">
      It changes ${e.changes.map(t=>t.name).join(", ")} while it runs, which Home Assistant may use as
      well. In a process of its own it changes only its own copy. If it is there to guard or to alter Home
      Assistant, <b>it does nothing there</b>, even if it says that it is running.
      ${e.early?l:n`<div class="actions">
            <button @click=${()=>this.inside=!0}>Run it inside Home Assistant, without any limits…</button>
          </div>`}
    </div>`}renderGroup(e){const t=te(this.options.permissions,e.id),s=this.choice[e.id],a=t.kind==="entities",i=e.asks.some(o=>"network"in o.allowed_by||"permission"in o.allowed_by)&&!!t.kind,r=this.chosenText(e.id);return n`<div class="perm">
      <div>
        <h3>${t.name}</h3>
        <p class="hint">${t.what}</p>
        ${e.asks.map(o=>n`<div style="margin-top:4px">
            ${o.opens}${o.what&&o.what!==o.opens?n` <span class="hint">${o.what}</span>`:l}
            ${ht(o.places,d=>{this.show(d)})}
          </div>`)}
        ${t.warns?n`<div class="note">${t.warns}</div>`:l}
        ${Qt(this.ai,e.id,e.asks.flatMap(o=>o.places??[]),o=>{this.show(o)})}
        ${s==="chosen"||s==="allow"?n`<p style="margin-top:6px"><span class="pill ${i&&s==="allow"?"wild":"list"}">${r}</span></p>`:l}
      </div>
      <div class="act">
        ${_e("guessed")}
        <button class="small" @click=${()=>this.askSomebody(`want:${e.asks[0].name}`)}>Copy for an AI</button>
        ${this.review.early?l:n`<span class="seg" role="group" aria-label=${t.name}>
          <button aria-pressed=${s==="deny"?"true":"false"} @click=${()=>this.deny(e)}>Deny</button>
          ${a||e.asks.some(o=>o.allowed_by.secret==="*")?l:n`<button
                aria-pressed=${s==="allow"?"true":"false"}
                @click=${()=>this.allow(e)}
              >
                ${i?"Allow all":e.asks.length===1?"Allow":"Allow these"}
              </button>`}
          ${t.kind?n`<button aria-pressed=${s==="chosen"?"true":"false"} @click=${()=>this.choose(e)}>
                Choose…
              </button>`:l}
        </span>`}
      </div>
    </div>`}chosenText(e){const t=this.draft;if(e==="see"||e==="control"){const a=t[e],i=[a.ha==="all"?"all of Home Assistant's":"",a.ext==="all"?"all of other extensions'":""],r=a.rules.map(([o,d,c])=>pt({text:c,by:d,never:o==="deny"}));return[...i,...r].filter(Boolean).join(", ")||"only its own"}return e==="internet"||e==="lan"?t.network[e]==="all"?"Everything":t.network.hosts.join(", ")||"nothing":t.permissions.includes(e)?"Allowed":{scripts:t.shares.starts,mqtt:t.shares.topics,native:t.shares.native,loads:t.shares.loads,secrets:[...t.shares.secrets,...t.shares.storage],others:t.shares.integrations,unreviewed:[...t.shares.actions,...t.shares.calls],files:t.shares.files.map(a=>`${a.path} (${a.write?"change":"read"})`),devices:t.devices.map(a=>this.options.devices[a]??a)}[e]?.join(", ")||"nothing"}set(e,t){this.choice={...this.choice,[e]:t}}deny(e){this.draft=Di(this.draft,ee(this.repo.access),e),this.set(e.id,"deny")}async allow(e){const t=te(this.options.permissions,e.id);if(t.group==="all"&&!t.kind)return this.choose(e);this.draft=at(this.draft,e.asks),this.set(e.id,"allow")}async choose(e){const t=te(this.options.permissions,e.id),s=["entities","names"].includes(t.kind)?await p.choices().catch(()=>{}):void 0,a=at(this.draft,e.asks.filter(r=>!Object.values(r.allowed_by).includes("*"))),i=await this.editor.open({info:t,who:this.repo.name,own:[],access:this.choice[e.id]==="chosen"?this.draft:a,options:this.options,choices:s});i&&(this.draft=ee(i),this.set(e.id,this.chosenText(e.id)==="nothing"||this.chosenText(e.id)==="only its own"?"deny":"chosen"))}renderFlags(e){const t=e.changed?.flags??[],s=e.changed?t:e.flags,a=e.changed?e.flags.length:0;return!s.length&&!a?l:n`<section class="card group">
      <header><h2>What stands out in its code</h2></header>
      <p class="hint" style="margin:0 0 6px">
        ${e.changed?s.length?"This is new in this version.":"Nothing new stands out in this version.":"This is about what no permission can hold. Most of it can be harmless."}
      </p>
      <psm-flags .flags=${s} .fresh=${!!e.changed}></psm-flags>
    </section>`}renderWhatElse(e){const t=e.changed,s=e.changed_files,a=e.packages,i=a.filter(o=>o.problem),r=t?[...t.packages.map(o=>o.from?o.to?`Python package ${o.name} ${o.from} is now ${o.to}`:`No longer needs ${o.name}`:`New Python package ${o.name} ${o.to??""}`),...t.gone.map(o=>`No longer: ${o}`)]:[];return n`
      ${r.length||s.length?n`<section class="card">
            <h2 style="font-size:16px">What else changed</h2>
            <ul style="margin:6px 0 0; padding-left:20px">${r.map(o=>n`<li>${o}</li>`)}</ul>
            ${s.length?n`<details style="margin-top:8px">
                  <summary>${s.length===1?"1 file":`${s.length} files`} changed</summary>
                  ${s.map(o=>n`<div class="mono hint">${o.how} ${o.path}</div>`)}
                </details>`:l}
          </section>`:l}
      ${!t&&a.length?n`<details class="card">
            <summary><b>Python packages that come along: ${a.length}</b></summary>
            ${a.map(o=>n`<div class="part">
                ${o.name} ${o.version??"(any version)"}
                <span class="hint">
                  ${o.there?"Home Assistant has it already;":""}
                  ${o.by?.length?`for ${o.by.join(", ")};`:""} ${o.uploaded?`uploaded ${new Date(o.uploaded).toLocaleDateString()}`:""} ${o.problem??""}
                </span>
              </div>`)}
          </details>`:l}
      ${i.length?n`<div class="banner warn">
            ${i.map(o=>o.name).join(", ")} could not be read, so there may be more to it.
          </div>`:l}
      ${e.unclear.length||e.programs.length?n`<details class="card">
            <summary><b>Also worth knowing: ${e.unclear.length+e.programs.length}</b></summary>
            ${e.programs.map(o=>n`<div class="part">Starts the program <code>${o.name}</code>
              <div class="hint mono">${o.places.join(", ")}</div></div>`)}
            ${e.unclear.map(o=>n`<div class="part">It ${o.name}
              <div class="hint mono">${o.places.join(", ")}</div></div>`)}
          </details>`:l}
    `}renderRights(e){return e.rights.length?n`<section class="card group">
      <header><h2>What it declares</h2></header>
      ${e.rights.map(t=>n`<div class="perm"><div>${t.name}</div><div class="act">${_e("declared")}</div></div>`)}
    </section>`:l}async install(e){this.busy=e.id,this.error="";try{const t=this.held?this.draft:void 0;this.inside&&e.isolated&&await p.repos.patch(e.id,{isolated:!1});const s=await p.repos.install(e.id,this.ref,t);this.go({page:"extension",id:e.id,notice:ut(e,s)})}catch(t){this.error=je(t),t instanceof b&&t.code==="AsksForMore"&&(this.review=void 0,this.choice={},await this.begin())}finally{this.busy=""}}};O([v()],T.prototype,"rid",2);O([v()],T.prototype,"ref",2);O([h()],T.prototype,"ai",2);O([v({type:Boolean})],T.prototype,"inside",2);O([v()],T.prototype,"said",2);O([h()],T.prototype,"repo",2);O([h()],T.prototype,"review",2);O([h()],T.prototype,"options",2);O([h()],T.prototype,"helper",2);O([h()],T.prototype,"choice",2);O([h()],T.prototype,"draft",2);O([h()],T.prototype,"sure",2);O([ue("psm-access-dialog")],T.prototype,"editor",2);O([ue("psm-code")],T.prototype,"code",2);T=O([y("psm-review-view")],T);function Di(e,t,s){const a=ee(e),{id:i,asks:r}=s,o=(d,c,u)=>[...d.filter(f=>!u(f)),...c.filter(u)];if(a.permissions=o(a.permissions,t.permissions,d=>d===i),(i==="see"||i==="control")&&(a[i]=structuredClone(t[i])),i==="devices"&&(a.devices=[...t.devices]),i==="internet"||i==="lan"){const d=r.map(c=>c.allowed_by.host);a.network[i]=t.network[i],a.network.hosts=o(a.network.hosts,t.network.hosts,c=>d.includes(c))}i==="files"&&(a.shares.files=structuredClone(t.shares.files));for(const{allowed_by:d}of r)for(const[c,u]of Object.entries(Zt))d[c]&&(a.shares[u]=[...t.shares[u]]);return a}var Ni=Object.defineProperty,Mi=Object.getOwnPropertyDescriptor,V=(e,t,s,a)=>{for(var i=a>1?void 0:a?Mi(t,s):t,r=e.length-1,o;r>=0;r--)(o=e[r])&&(i=(a?o(t,s,i):o(i))||i);return a&&i&&Ni(t,s,i),i};let M=class extends w{constructor(){super(...arguments),this.busy=!1,this.error="",this.notice="",this.scanned=[],this.scannedHost="",this.removing=""}connectedCallback(){super.connectedCallback(),this.loadHelper(),this.loadCertificates(),this.loadMachines()}async loadMachines(){try{this.machines=await p.machines.list()}catch{this.machines=void 0}}async loadCertificates(){try{this.certificates=await p.certificates.list()}catch{this.certificates=void 0}}async loadHelper(){try{this.helper=await p.helper.status()}catch{this.helper=void 0}}render(){return n`
      ${this.error?n`<div class="banner bad">${this.error}</div>`:l}
      ${this.notice?n`<div class="banner ok">${this.notice}</div>`:l}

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

        ${this.scanned.length?n`
              <div style="margin-top:16px">
                <h3>${this.scannedHost} offered these keys</h3>
                <dl style="margin-top:10px">
                  ${this.scanned.map(e=>n`<dt>${e.type}</dt>
                      <dd class="mono">${e.fingerprint}</dd>`)}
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
        ${this.certificates?.map(e=>this.certificate(e))}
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

      <psm-ai-settings></psm-ai-settings>
      ${this.machines?this.renderMachines(this.machines):l}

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
        ${this.info?.supervisor?l:n`<div class="banner warn" style="margin-top:12px">
              No Supervisor connection, so Core actions are unavailable. This is expected when
              running outside Home Assistant.
            </div>`}
      </div>

      <div class="card">
        <h2>Helper</h2>
        <p class="hint">
          A small integration that does in Home Assistant what an add-on cannot. It runs integrations
          in processes of their own, so that one that hangs or crashes takes only itself down, and
          loads their updates without a restart. Installing the helper itself needs one.
        </p>
        <p>${this.helperText()}</p>
        ${this.renderHelperNews()}
        <div class="actions">
          ${this.helper?.state==="not_installed"||this.helper?.state==="outdated"?n`<button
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
          ${this.info?.dev_mode?n`<dt>Mode</dt><dd>development</dd>`:l}
        </dl>
      </div>
    `}renderMachines(e){return n`
      <div class="card">
        <h2>Other machines</h2>
        <p class="hint">
          An integration can run on another machine, next to the device it is for: a Bluetooth or
          serial adapter in the garage, say. Home Assistant shows it as if it were here.
        </p>
        ${e.machines.map(t=>this.machine(t,e.home_assistant))}
        <h4>Add one</h4>
        <p class="hint" style="margin:0 0 8px">
          It needs Docker. Start this there, and it shows a code (with
          <code>docker logs psm-agent</code>):
        </p>
        ${e.command?n`<textarea readonly rows="5" @focus=${t=>t.target.select()}>
${e.command}</textarea
            >`:n`<div class="banner warn">
              Home Assistant does not know its own address in the home network. Set it under
              Settings, System, Network.
            </div>`}
        <form @submit=${this.onPair} style="margin-top:12px">
          <div class="grid2">
            <label><span>Name</span><input name="name" required placeholder="Garage" /></label>
            <label><span>Address</span><input name="address" required placeholder="192.168.1.20" /></label>
            <label>
              <span>Port</span>
              <input name="port" type="number" min="1" max="65535" value=${String(e.port)} />
            </label>
            <label>
              <span>Code</span>
              <input name="code" class="mono" required autocomplete="off" spellcheck="false" />
            </label>
          </div>
          <div class="actions">
            <button class="primary" ?disabled=${this.busy} type="submit">Add</button>
          </div>
        </form>
      </div>
    `}machine(e,t){const s=e.home_assistant&&e.home_assistant!==t;return n`
      <div style="margin:14px 0">
        <div class="row">
          <h3 class="grow">${e.name}</h3>
          <span class="pill ${e.problem?"bad":s?"warn":"ok"}">
            ${e.problem?"does not answer":s?"other version":"ready"}
          </span>
          <button
            class="small"
            ?disabled=${this.busy||e.used_by.length>0}
            title=${e.used_by.length?`${e.used_by.join(", ")} runs there`:""}
            @click=${()=>this.onForget(e)}
          >
            Remove
          </button>
        </div>
        <p class="hint" style="margin:2px 0 0">
          ${e.address}:${e.port}${e.used_by.length?`, runs ${e.used_by.join(", ")}`:""}
          ${e.problem?n`<br />${e.problem}`:l}
          ${s?n`<br />It has Home Assistant ${e.home_assistant} and needs ${t}, the same
                as here. Remove the container there and start it again with the command below. It
                stays paired.`:l}
        </p>
      </div>
    `}onPair(e){e.preventDefault();const t=e.target,s=new FormData(t),a=i=>String(s.get(i)??"").trim();this.run(async()=>{const i=a("name");this.machines=await p.machines.pair({name:i,address:a("address"),port:Number(a("port")),code:a("code")}),this.notice=`${i} is paired. Choose it in the details of an integration.`,t.reset()})}onForget(e){this.run(async()=>{this.machines=await p.machines.forget(e.name),this.notice=`Removed ${e.name}`})}certificate(e){const t=new Date(e.not_after),s=t.getTime()-Date.now()<60*864e5;return n`
      <div style="margin:14px 0">
        <h3>${e.title}</h3>
        <dl style="margin-top:8px">
          <dt>Fingerprint</dt>
          <dd class="mono" style="overflow-wrap:anywhere">${e.fingerprint}</dd>
          <dt>Valid until</dt>
          <dd>${t.toLocaleDateString()}${s?" (soon)":l}</dd>
          <dt>Home Assistant</dt>
          <dd>
            ${e.trusted===null?"will trust it once the helper is up to date and has started":e.trusted?"trusts it":"does not trust it, see its log"}
          </dd>
        </dl>
        <div class="actions">
          ${this.removing===e.fingerprint?n`<button
                  class="danger"
                  ?disabled=${this.busy}
                  @click=${()=>this.onRemoveCertificate(e)}
                >
                  Remove ${e.title}
                </button>
                <button @click=${()=>this.removing=""}>Keep it</button>`:n`<button ?disabled=${this.busy} @click=${()=>this.removing=e.fingerprint}>
                Remove
              </button>`}
        </div>
      </div>
    `}onCertificate(e){e.preventDefault();const t=e.target,s=String(new FormData(t).get("pem")??"");this.run(async()=>{const a=new Set(this.certificates?.map(r=>r.fingerprint));this.certificates=await p.certificates.add(s);const i=this.certificates.filter(r=>!a.has(r.fingerprint));this.notice=i.length?`Added ${i.map(r=>r.title).join(", ")}`:"That one was here already",t.reset()})}onRemoveCertificate(e){this.run(async()=>{this.certificates=await p.certificates.remove(e.fingerprint),this.removing="",this.notice=`Removed ${e.title}. Home Assistant stops trusting it at its next start.`})}async run(e){this.busy=!0,this.error="",this.notice="";try{await e()}catch(t){this.error=t instanceof b?t.message:String(t)}finally{this.busy=!1}}onScan(e){e.preventDefault();const t=new FormData(e.target),s=String(t.get("host")??"").trim(),a=Number(t.get("port")??22);this.run(async()=>{const i=await p.hosts.scan(s,a);this.scanned=i.keys,this.scannedHost=`${i.host}:${i.port}`})}onTrust(){this.run(async()=>{const e=await p.hosts.trust(this.scanned.map(t=>t.line));this.notice=`Added ${e.added} host ${e.added===1?"key":"keys"}`,this.scanned=[]})}helperText(){const e=this.helper;if(!e)return"Checking…";switch(e.state){case"active":return`Active (helper ${e.running_version}).`;case"restart_needed":return"Installed. Restart Home Assistant once to start it.";case"outdated":return`Active (helper ${e.running_version}); version ${e.bundled_version} is available.`;case"ready":return`Active (helper ${e.running_version}); version ${e.bundled_version} starts with Home Assistant's next restart.`;default:return"Not installed: integrations run inside Home Assistant, and their updates need a restart."}}renderHelperNews(){const e=this.helper;if(!e)return l;const t=e.review&&!e.review.known?e.review:null;return n`
      ${e.missing.length?n`<div class="banner bad">
            Does not work with this version of Home Assistant:
            <ul style="margin:4px 0 0; padding-left:18px">
              ${e.missing.map(s=>n`<li>${s}</li>`)}
            </ul>
          </div>`:l}
      ${e.inside.length?n`<div class="banner warn">
            ${e.inside.join(", ")}: inside Home Assistant until the next version of it or of the
            helper, where nothing limits what they do.
          </div>`:l}
      ${t?n`<div class="banner warn">
            What integrations may use of Home Assistant was reviewed for
            ${t.made_for.join(" and ")}, and this is ${t.home_assistant}.
            ${t.changed?n`The code behind ${t.changed} of the reviewed functions and actions has
                  changed since. They go on working.`:l}
            What is new in it stays refused until an update of this add-on, or until you allow it.
          </div>`:l}
    `}onInstallHelper(){this.run(async()=>{this.helper=await p.helper.install(),this.notice="Helper installed. Restart Home Assistant once to start it."})}onRestart(){this.run(async()=>{await p.core.restart(),this.notice="Restart requested. Home Assistant will be unreachable for a moment."})}};M.styles=[A,S];V([v({attribute:!1})],M.prototype,"info",2);V([h()],M.prototype,"busy",2);V([h()],M.prototype,"error",2);V([h()],M.prototype,"notice",2);V([h()],M.prototype,"scanned",2);V([h()],M.prototype,"scannedHost",2);V([h()],M.prototype,"helper",2);V([h()],M.prototype,"certificates",2);V([h()],M.prototype,"removing",2);V([h()],M.prototype,"machines",2);M=V([y("psm-settings-view")],M);var ji=Object.defineProperty,Li=Object.getOwnPropertyDescriptor,Te=(e,t,s,a)=>{for(var i=a>1?void 0:a?Li(t,s):t,r=e.length-1,o;r>=0;r--)(o=e[r])&&(i=(a?o(t,s,i):o(i))||i);return a&&i&&ji(t,s,i),i};let pe=class extends w{constructor(){super(...arguments),this.busy=!1,this.error="",this.notice="",this.mode="none"}render(){return n`
      ${this.error?n`<div class="banner bad">${this.error}</div>`:l}
      ${this.notice?n`<div class="banner ok">${this.notice}</div>`:l}
      ${this.status.passphrase_set?this.renderConfigured():this.renderSetup()}
      ${this.renderExplainer()}
    `}renderSetup(){return n`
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
    `}renderConfigured(){const{unlocked:e,retry_after:t,failed_attempts:s,kdf_n:a}=this.status;return n`
      <div class="card">
        <div class="row">
          <h2 class="grow">Vault</h2>
          <span class="pill ${e?"ok":"warn"}">${e?"unlocked":"locked"}</span>
        </div>
        <p class="hint">
          ${e?"Protected credentials are available until the add-on restarts.":"Protected repositories cannot be reached until you unlock."}
        </p>

        ${e?this.renderUnlocked():this.renderUnlock(t,s)}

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
    `}renderUnlock(e,t){return n`
      <form @submit=${this.onUnlock}>
        <label>
          <span>Passphrase</span>
          <input name="passphrase" type="password" autocomplete="current-password" required />
        </label>
        ${e>0?n`<div class="banner warn">
              ${t} failed ${t===1?"attempt":"attempts"}. Wait
              ${Math.ceil(e)}s before trying again.
            </div>`:l}
        <div class="actions">
          <button class="primary" ?disabled=${this.busy||e>0} type="submit">Unlock</button>
        </div>
      </form>
    `}renderUnlocked(){return n`
      <div class="actions">
        <button @click=${this.onLock} ?disabled=${this.busy}>Lock now</button>
        <button @click=${()=>this.mode=this.mode==="change"?"none":"change"}>
          Change passphrase
        </button>
        <button class="danger" @click=${()=>this.mode=this.mode==="remove"?"none":"remove"}>
          Remove passphrase
        </button>
      </div>
    `}renderChange(){return n`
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
    `}renderRemove(){return n`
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
    `}renderExplainer(){return n`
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
    `}async run(e,t){this.busy=!0,this.error="",this.notice="";try{const s=await e();this.notice=t,this.mode="none",this.dispatchEvent(new CustomEvent("vault-changed",{detail:s,bubbles:!0,composed:!0}))}catch(s){this.error=s instanceof b?s.message:String(s),this.dispatchEvent(new CustomEvent("vault-refresh",{bubbles:!0,composed:!0}))}finally{this.busy=!1}}onCreate(e){e.preventDefault();const t=e.target,s=new FormData(t),a=String(s.get("passphrase")??"");if(a!==String(s.get("confirm")??"")){this.error="The two passphrases do not match";return}this.run(()=>p.vault.setPassphrase(a),"Passphrase set, vault unlocked")}onUnlock(e){e.preventDefault();const t=new FormData(e.target);this.run(()=>p.vault.unlock(String(t.get("passphrase")??"")),"Vault unlocked")}onLock(){this.run(()=>p.vault.lock(),"Vault locked")}onChange(e){e.preventDefault();const t=new FormData(e.target);this.run(()=>p.vault.change(String(t.get("current")??""),String(t.get("next")??"")),"Passphrase changed")}onRemove(e){e.preventDefault();const t=new FormData(e.target);this.run(()=>p.vault.remove(String(t.get("passphrase")??"")),"Passphrase removed")}};pe.styles=[A,S];Te([v({attribute:!1})],pe.prototype,"status",2);Te([h()],pe.prototype,"busy",2);Te([h()],pe.prototype,"error",2);Te([h()],pe.prototype,"notice",2);Te([h()],pe.prototype,"mode",2);pe=Te([y("psm-vault-view")],pe);var Ui=Object.defineProperty,Wi=Object.getOwnPropertyDescriptor,G=(e,t,s,a)=>{for(var i=a>1?void 0:a?Wi(t,s):t,r=e.length-1,o;r>=0;r--)(o=e[r])&&(i=(a?o(t,s,i):o(i))||i);return a&&i&&Ui(t,s,i),i};const Fi=[["repos","Extensions"],["permissions","Permissions"],["ahead","Home Assistant"],["credentials","Credentials"],["vault","Vault"],["settings","Settings"]],zi=I`
  :host {
    display: block;
    min-height: 100vh;
    background: var(--psm-bg);
    color: var(--psm-fg);
    font: 14px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  }
  .page {
    max-width: 1080px;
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
`;let j=class extends w{constructor(){super(...arguments),this.tab="repos",this.credentials=[],this.fatal="",this.trouble="",this.away=!1,this.renewal=""}connectedCallback(){super.connectedCallback(),this.bootstrap(),window.addEventListener("psm-away",e=>this.away=e.detail),this.addEventListener("vault-changed",e=>{this.status=e.detail,this.loadCredentials()}),this.addEventListener("go",e=>{const t=e.detail;this.tab=t.page==="permissions"?"permissions":"repos",this.at=t.page==="extension"||t.page==="review"?t:void 0,window.scrollTo(0,0)}),this.addEventListener("vault-refresh",()=>{this.loadStatus()}),this.addEventListener("credentials-changed",()=>{this.loadCredentials(),this.loadStatus()})}render(){if(this.fatal)return n`<div class="page"><div class="banner bad">${this.fatal}</div></div>`;if(!this.status)return n`<div class="page"><div class="empty">
        ${this.away?"Home Assistant does not answer at the moment. It may be starting…":"Loading…"}
      </div></div>`;const e=this.status.passphrase_set&&!this.status.unlocked;return n`
      <div class="page">
        <h1>Private Sources</h1>
        <nav>
          ${Fi.map(([t,s])=>n`
              <button class="tab ${this.tab===t?"active":""}" @click=${()=>{this.tab=t,this.at=void 0}}>
                ${s}
                ${t==="vault"&&this.status?.passphrase_set?n`<span class="dot ${this.status.unlocked?"ok":"warn"}"></span>`:l}
                ${t==="credentials"&&this.wantsRecovery()?n`<span class="dot warn"></span>`:l}
              </button>
            `)}
        </nav>

        ${e&&this.tab!=="vault"?n`<div class="banner warn">
              The vault is locked. Protected repositories cannot be reached until you unlock it on
              the Vault tab.
            </div>`:l}

        ${this.away&&this.renewal!=="restarting"?n`<div class="banner warn" role="status">
              Home Assistant does not answer at the moment. It may be starting. This page goes on by itself
              as soon as it does.
            </div>`:l}
        ${this.renderHelper()}
        <main>${this.renderTab()}</main>
      </div>
    `}renderHelper(){const{state:e,bundled_version:t}=this.helper??{};if(this.renewal==="restarting")return n`<div class="banner ok">Home Assistant is restarting. This page works again in a minute.</div>`;if(this.renewal==="later"||!["outdated","restart_needed","ready"].includes(e??""))return l;const s={outdated:`The helper in Home Assistant is an older one. Version ${t} needs one restart.`,restart_needed:"The new helper is installed. Restart Home Assistant to start it. Until then, integrations in processes of their own cannot be started anew.",ready:`Version ${t} of the helper is ready, and starts with the next restart of Home Assistant.`}[e];return n`${this.trouble?n`<div class="banner bad">${this.trouble}</div>`:l}
    <div class="banner ${e==="ready"?"ok":"warn"} row">
      <span class="grow">${this.renewal==="asking"?"Restart Home Assistant now? Nothing in the house can be controlled for a minute.":s}</span>
      <button @click=${()=>this.renewal=this.renewal?"":"later"}>${this.renewal?"Cancel":"Later"}</button>
      <button class="primary" @click=${this.onRenew}>
        ${this.renewal?"Restart":e==="outdated"?"Update and restart":"Restart"}
      </button>
    </div>`}async onRenew(){if(!this.renewal){this.renewal="asking";return}this.renewal="restarting",this.trouble="";try{this.helper?.state==="outdated"&&await p.helper.install(),await p.core.restart()}catch(e){this.trouble=e instanceof b?e.message:String(e),this.renewal="",await this.loadHelper();return}for(;this.renewal==="restarting";)await new Promise(e=>setTimeout(e,5e3)),await this.loadHelper(),this.helper?.state==="active"&&(this.renewal="")}async loadHelper(){try{this.helper=await p.helper.status()}catch{}}renderTab(){const e=this.status;switch(this.tab){case"vault":return n`<psm-vault-view .status=${e}></psm-vault-view>`;case"credentials":return n`<psm-credentials-view .status=${e}></psm-credentials-view>`;case"permissions":return n`<psm-permissions-view></psm-permissions-view>`;case"ahead":return n`<psm-ahead-view></psm-ahead-view>`;case"settings":return n`<psm-settings-view .info=${this.info}></psm-settings-view>`;default:return this.renderExtensions()}}renderExtensions(){const e=this.at;return e?.page==="extension"?n`<psm-extension-view
        .rid=${e.id}
        .tab=${e.tab??"permissions"}
        .said=${e.notice??""}
        .credentials=${this.credentials}
      ></psm-extension-view>`:e?.page==="review"?n`<psm-review-view .rid=${e.id} .ref=${e.ref} .inside=${e.inside??!1} .said=${e.notice??""}></psm-review-view>`:n`<psm-repos-view .credentials=${this.credentials}></psm-repos-view>`}async bootstrap(){this.applyTheme();try{const[e,t]=await Promise.all([p.info(),p.vault.status()]);this.info=e,this.status=t,this.loadHelper(),await this.loadCredentials()}catch(e){this.fatal=e instanceof b?e.message:String(e)}}async applyTheme(){const e=window.matchMedia("(prefers-color-scheme: dark)").matches;try{const t=await p.theme(e),s=document.documentElement;for(const[a,i]of Object.entries(t.variables))s.style.setProperty(`--${a}`,i)}catch{}}wantsRecovery(){const e=this.status;return e.lost>0||!e.recovery_made_at&&this.credentials.some(t=>t.tier==="unattended")}async loadStatus(){try{this.status=await p.vault.status()}catch{}}async loadCredentials(){try{this.credentials=await p.credentials.list()}catch{this.credentials=[]}}};j.styles=[A,S,zi];G([h()],j.prototype,"tab",2);G([h()],j.prototype,"at",2);G([h()],j.prototype,"status",2);G([h()],j.prototype,"info",2);G([h()],j.prototype,"credentials",2);G([h()],j.prototype,"fatal",2);G([h()],j.prototype,"helper",2);G([h()],j.prototype,"trouble",2);G([h()],j.prototype,"away",2);G([h()],j.prototype,"renewal",2);j=G([y("psm-app")],j);
