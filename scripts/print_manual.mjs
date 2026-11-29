// Render the generated manual into a print-ready PDF.
import { chromium } from 'playwright';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';
const browser=await chromium.launch({headless:true});
try{
 const page=await browser.newPage();
 await page.goto(pathToFileURL(resolve('manual-export/manual.html')).href,{waitUntil:'load'});
 await page.pdf({path:'manual-export/qFT8-Pi-Bridge-manual.pdf',format:'A4',printBackground:true,preferCSSPageSize:true,displayHeaderFooter:true,headerTemplate:'<span></span>',footerTemplate:'<div style="font-size:9px;width:100%;text-align:center;color:#536373">qFT8 Pi Bridge · <span class="pageNumber"></span> / <span class="totalPages"></span></div>'});
}finally{await browser.close();}
