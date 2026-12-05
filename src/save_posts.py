import asyncio
import random
import regex as re
import sys
from pathlib import Path

from src.browser import launch_browser_with_fallback
from .config import (
    DEFAULT_USER_DATA_DIR,
    update_status, USERNAME_PATTERN,
)
from .utils import get_logged_in, SuspendedException, DeletedException

# Add the parent directory of this file to the Python path if running as a script
if __name__ == "__main__" and not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    __package__ = "src"

from openpyxl import load_workbook
from playwright.async_api import Page, async_playwright

import json
import os
import hashlib
from datetime import datetime, timezone
from .progress import ProgressTracker, STATUS_SAVED, STATUS_FAILED, STATUS_DELETED, STATUS_SUSPENDED, STATUS_SKIPPED

# ==============================================================================
# CSS & STYLING CONSTANTS
# ==============================================================================

CUSTOM_CSS = r"""
body > article > div.b-singlepost-qrcode.ng-isolate-scope{display: none;}
.b-leaf-footer{display: none;}  
.b-singlepost .i-ljuser B,.b-singlepost-meta-title{font-family:ProximaNova,Tahoma,Arial,sans-serif;font-weight:600}
.b-singlepost{margin:0;padding:30px 0 0;color:#242F33}
.b-singlepost BUTTON:focus,.b-singlepost INPUT:focus,.b-singlepost SELECT:focus,.b-singlepost TEXTAREA:focus{outline-color:#00A3D9}
.b-singlepost-about{margin:0 30px}.b-singlepost-author{margin:0 0 1em;display:-webkit-flex;display:-ms-flexbox;display:flex}
.b-singlepost-author:after{content:"";display:table;border-collapse:collapse;clear:both}
.b-singlepost-author-userpic{float:left;margin:0;padding:0 18px 0 0}
.b-singlepost-author-userpic IMG{border-radius:5px}
.b-singlepost-author-userinfo{margin:0;display:-webkit-flex;display:-ms-flexbox;display:flex;-webkit-flex-direction:column;-ms-flex-direction:column;flex-direction:column}
.b-singlepost-author-userinfo-print{display:none}
.b-singlepost-author-date{font-size:.875rem;letter-spacing:normal;color:#7A9199}
.b-singlepost-author-position{margin:0;color:#7A9199}
.b-singlepost-author-position::before{content:"\00b7\00a0"}
.b-singlepost-author-position a:link,.b-singlepost-author-position a:visited{color:#7A9199}
.b-singlepost-author-position a:active,.b-singlepost-author-position a:hover{color:#00A3D9}
.b-singlepost-author-addfriend{margin-top:auto;padding-top:10px}
.b-singlepost-standout{margin:0;text-align:center;display:none;}
.b-singlepost-wrapper{display:-webkit-flex;display:-ms-flexbox;display:flex;-webkit-flex-direction:column;-ms-flex-direction:column;flex-direction:column;max-width:1100px;margin:0 30px 2.5em}
.b-singlepost-meta{margin:0 0 1.3em;padding:0;list-style:none;font-size:.875rem;letter-spacing:normal}
.b-singlepost-meta-item{margin:0;padding:0;list-style:none}
.b-singlepost-meta-title{text-transform:uppercase;letter-spacing:.05em;color:#839399}
.b-singlepost-meta-title B{font-weight:600}.b-singlepost-meta-data A{margin-right:6px}
.b-singlepost-meta-data A:last-child{margin-left:6px}
.category-panel+.b-singlepost-meta,.category-panel+.copyrighted{margin-top:16px}
.b-singlepost-wrapper .ljlikus-button .svgicon{stroke:#7A9199;stroke-width:2.5px}
.b-singlepost-wrapper .ljlikus--like-active .svgicon{fill:#FF4C44;stroke-width:0}
.b-singlepost-wrapper .ljlikus-action{font-size:14px;font-weight:700}
.b-singlepost-title{display:block;margin:.9em 0 .5em;padding:0;font:300 2.0625em/1 ProximaNova,Helvetica,Arial,sans-serif;color:#242F33}
.b-singlepost-title A:link{color:#242F33}.b-singlepost-title A:visited{color:#5CB7D6}
.b-singlepost-title A:active,.b-singlepost-title A:hover{color:#00A3D9}
.b-singlepost-title .i-posticon-wrapper{display:inline-block;margin:0;padding:0;background-image:url(/air/default_theme/img/sprite.png?v=40848);background-image:url(/air/default_theme/img/sprite.svg?v=40878),none;background-repeat:no-repeat;background-position:0 0}
.b-singlepost-title .i-posticon{visibility:hidden}.b-singlepost-title .i-posticon-delayed{display:-webkit-inline-flex;display:-ms-inline-flexbox;display:inline-flex;vertical-align:-2px}
.b-singlepost-title .i-posticon-delayed .flaticon--hourglass{width:18px;height:26px}
.b-singlepost-title .i-posticon-sticky{width:28px;height:33px;background-position:-160px -320px}
.b-singlepost-title .i-posticon-private{width:22px;height:29px;background-position:0 -320px}
.b-singlepost-title .i-posticon-friendsonly{width:32px;height:34px;background-position:-120px -320px}.b-singlepost-title .i-posticon-protected{width:22px;height:33px;background-position:-40px -320px}HTML BODY .b-singlepost-title .i-ljuser-userhead{vertical-align:baseline!important}
.b-singlepost-body{position:relative;margin:0 0 1.3em}
.b-singlepost-body--delayed .lj-like{display:none!important}
.b-singlepost-body:after{content:"";display:table;border-collapse:collapse;clear:both}.b-singlepost-body FIGURE,.b-singlepost-body P{margin:0 0 1.5em}
.b-singlepost-body BLOCKQUOTE{margin:0 0 1.5em 1.5em;font-style:italic;color:#666}
.b-singlepost-body PRE{white-space:pre;white-space:pre-wrap;word-wrap:break-word;line-height:1.5em}
.b-singlepost-body IMG:not(.emoji){height:auto!important;max-width:100%;max-height:2048px;box-sizing:border-box}
.b-singlepost-body .b-mediaplaceholder{max-width:100%}
.b-singlepost-tags{margin:0 0 .85em;font-size:.875rem;letter-spacing:normal}
.b-singlepost-tags STRONG{margin:0;text-transform:uppercase;letter-spacing:.05em;font-family:ProximaNova,Tahoma,Arial,sans-serif;font-weight:600;color:#839399}
.b-singlepost-withbodybanner .b-singlepost-wrapper{max-width:none}
.b-leaf-article,.b-singlepost-withbodybanner .b-singlepost-body,.b-singlepost-withbodybanner .b-singlepost-bodywrapper .b-singlepost-body,.b-singlepost-withbodybanner .b-singlepost-meta,.b-singlepost-withbodybanner .b-singlepost-tags,.b-singlepost-withbodybanner .b-singlepost-title{max-width:1100px}.b-singlepost-withbodybanner .b-singlepost-bodywrapper{position:relative}
.b-singlepost-postbanner:not(.ljsale--empty){float:right;margin:30px;width:300px}
.b-singlepost-postbanner:first-child{margin-top:0}.b-singlepost-bodybanner{display:none}
.b-singlepost-withbodybanner .b-singlepost-bodybanner{display:none;position:absolute;top:0;right:0;bottom:0;left:1120px}
.b-singlepost-withbodybanner .b-singlepost-bodybanner .allbanners-close{text-align:center}.b-singlepost-withbodybanner .b-singlepost-bodybanner .ljsale__inner{width:300px}
.b-singlepost-withbodybanner .b-singlepost-bodybanner .allbanners DIV[id*=AdFox] DIV:empty,.b-singlepost-withbodybanner .b-singlepost-bodybanner .allbanners DIV[id*=AdFox]:empty{margin-top:-30px}
.b-singlepost-withbodybanner .b-singlepost-bodybanner .allbanners DIV[id*=AdFox] DIV:empty~IFRAME[style*=width][style*=height]{margin-top:30px;margin-left:auto;margin-right:auto}@media all and (min-width:1470px){.b-singlepost-withbodybanner .b-singlepost-bodybanner{display:block}}
.b-singlepost-addfriend-link{display:inline-block;height:28px;line-height:28px;padding:0 12px;border:1px solid silver;border-radius:2px;font-weight:700}.b-singlepost-reactions{display:-webkit-flex;display:-ms-flexbox;display:flex;-webkit-align-items:center;-ms-flex-align:center;align-items:center}.b-singlepost-reactions-likes,[nglj-like-react]{margin-right:20px;display:none;}
.b-singlepost-afterpostbanner{margin:0 30px;display:none;}.b-singlepost-afterpostbanner:not(.ljsale--empty){padding:20px 0;border-top:1px solid #DAE3E6;display:none;}.b-singlepost-afterpostbanner[lj0sale0init*=super_footer]:not(.ljsale--empty){padding:0;border-top:0}
.appwidget-journalpromo{margin:0 0 30px}.b-singlepost-prevnext{position:relative;margin:0 30px;padding:1.5em 0;border-top:1px solid #DAE3E6}.b-singlepost-prevnext-drag{display:none}
.b-singlepost-prevnext-items{margin:0 25px;padding:0;list-style:none}.b-singlepost-prevnext-items:after{content:"";display:table;border-collapse:collapse;clear:both}
.b-singlepost-prevnext-item{position:relative;margin:0;padding:0}.b-singlepost-prevnext-prev{float:left}.b-singlepost-prevnext-next{float:right;text-align:right}
.b-singlepost-prevnext-author{margin:0}.b-singlepost-prevnext-link{display:block;margin:.3em 0 0;font-size:.875rem;letter-spacing:normal}.b-singlepost-prevnext-arrow,.b-singlepost-prevnext-arrow .flaticon{position:absolute;top:0;bottom:0;margin:auto}.b-singlepost-prevnext-arrow{width:25px}
.b-grove,.b-singlepost-prevnext-inner{margin:0}.b-singlepost-prevnext-link:hover .flaticon{fill:currentColor}.b-singlepost-prevnext-arrow-left{left:-25px}
.b-singlepost-prevnext-arrow-right{right:-25px}.b-singlepost-prevnext-arrow-right .flaticon{right:0}

.b-grove .b-tree.svgpreloader:after{position:absolute;top:5em;left:50%;display:none;margin-left:-15px}.b-leaf,.b-tree{position:relative}
.b-grove-switchview{display:none;margin:0;text-align:center}.b-grove-loading .b-grove-switchview,.b-grove-loading .b-tree.svgpreloader:after{display:block}#js .b-grove-loading .b-tree-twig .b-leaf-inner .b-leaf-header .b-leaf-actions,.b-grove-loading .b-tree-twig{visibility:hidden!important}.b-grove-3comments{margin-bottom:24px}
.b-tree{margin:0 30px}.b-leaf{margin:20px 0 10px}.b-leaf::after{content:"";display:table;border-collapse:collapse;clear:both}.b-leaf-inner.svgpreloader:after{position:absolute;top:2px;right:0;display:none}.b-tree-twig:first-child .b-leaf{margin-top:0}.b-leaf-inner{position:relative;min-width:400px}
.b-leaf-header{display:table;position:relative;width:100%;margin:0 0 7px;background:#E3F3FA}.b-leaf-header::after{content:"";display:table;border-collapse:collapse;clear:both}.b-leaf-userpic{display:table-cell;position:relative;width:100px;height:100px;margin:0;border-collapse:collapse;vertical-align:top}
.b-leaf-userpic-inner{display:block;display:table-cell;width:100px;height:100px;margin:0;padding:0;vertical-align:middle;text-align:center}
.b-leaf-userpic IMG{border:0;vertical-align:top}.b-leaf-details{display:table-cell;margin:0;padding:0 0 0 1em;vertical-align:top}
.b-leaf-subject{margin:3px 0 0;font-size:1em;font-weight:700}.b-leaf-subject-link:active,.b-leaf-subject-link:hover,.b-leaf-subject-link:link,.b-leaf-subject-link:visited{pointer-events:none;color:#242F33}.b-leaf-username{margin:7px 0 5px}.i-ljuser-withalias.i-ljuser-showalias .i-ljuser-alias{display:none}
.b-leaf-ipaddr{margin:0 0 0 1em;font-size:.875rem;letter-spacing:normal}.b-leaf-badge{display:none;margin:0 .5em 0 0;padding:3px 10px;border-radius:10px;font:600 .8em/1 ProximaNova,Tahoma,Arial,sans-serif;text-transform:uppercase}
.html-ie11 .b-leaf-badge{padding:4px 10px 0}.b-leaf-badge-best{background:#39BF71;color:#FFF}
.b-leaf-badge-promo{background:#FD8F40;color:#FFF}.b-leaf-best .b-leaf-badge-best,.b-leaf-promo .b-leaf-badge-promo{display:inline}
.b-leaf-meta{display:inline-block;margin:0 1.5em 7px 0;vertical-align:top;font-size:.875rem;letter-spacing:normal}
.b-leaf-createdtime{margin:0}
.b-leaf-shorttime{display:none;margin:0}.b-leaf-editedtime{margin:0 0 0 1em}
.b-leaf-permalink:link,.b-leaf-permalink:visited{color:inherit}
.b-leaf-actions-item A:link,.b-leaf-actions-item A:visited,.b-leaf-permalink:active,.b-leaf-permalink:hover,.b-leaf:hover 
.b-leaf-permalink:link,.b-leaf:hover .b-leaf-permalink:visited{color:#00A3D9}.b-leaf-actions{margin:0;padding:0;list-style:none;text-transform:uppercase;letter-spacing:.05em;font-size:.875rem;font-family:ProximaNova,Tahoma,Arial,sans-serif;font-weight:600}.b-leaf-header .b-leaf-actions{display:inline-block;margin:0 0 7px;vertical-align:top}#js .b-leaf-header .b-leaf-actions{visibility:hidden}#js .b-grove-hover .b-leaf:hover .b-leaf-header .b-leaf-actions,#js .b-leaf-hover .b-leaf-header .b-leaf-actions,.b-tree-promo .b-leaf-actions-cancel_promo{visibility:visible}
.b-leaf-footer .b-leaf-actions{display:-webkit-flex;display:-ms-flexbox;display:flex;-webkit-flex-wrap:wrap;-ms-flex-wrap:wrap;flex-wrap:wrap;float:none}
.b-leaf-footer .b-leaf-actions:after,.b-leaf-footer .b-leaf-actions:before{display:table;border-collapse:collapse;content:""}
.b-leaf-actions:after{clear:both}.b-leaf-actions-item{float:left;margin:0 1.5em 0 0;padding:0;white-space:nowrap}
.b-leaf-actions-item A{display:inline-block;margin:0;padding:0}
.b-leaf-actions-item A:active,.b-leaf-actions-item A:focus,.b-leaf-actions-item A:hover{color:#0086B3}
.b-leaf-actions-item .reaction-stats{margin:-5px 0;display:none;}
.b-leaf-actions-check{color:#00A3D9;display:none;}
.b-leaf-actions-checkbox{margin:0;padding:0;vertical-align:0}.b-leaf-actions-label{cursor:pointer}.b-leaf-actions-label-text{margin:0 0 .1em;pointer-events:none}.b-leaf-actions-label:hover{color:#0086B3}.b-leaf-actions-collapse,.b-leaf-full .b-leaf-footer .b-leaf-actions-check{display:none}#js .b-leaf-actions-collapse{display:block}#js 
.b-leaf-actions-expand,#js .b-leaf-full .b-leaf-footer .b-leaf-actions-collapse,.b-leaf-actions-expand,.b-leaf-actions-new{display:none}
.b-leaf-actions-cancel_promo,.b-leaf-actions-promote{position:absolute;bottom:47px;right:1em;margin:0}.b-tree-promo .b-controls-best{visibility:hidden}.b-leaf-actions-cancel_promo A,.b-leaf-actions-promote A{display:inline;padding:.5em .75em .4em;border:1px solid;border-radius:3px;box-sizing:border-box}.b-leaf-actions-cancel_promo A:link,.b-leaf-actions-cancel_promo A:visited{color:#C00}
.b-leaf-actions-cancel_promo A:active,.b-leaf-actions-cancel_promo A:focus,.b-leaf-actions-cancel_promo A:hover{color:#A60000}
.b-leaf-withsubject .b-leaf-actions-cancel_promo,.b-leaf-withsubject .b-leaf-actions-promote{bottom:34px}
.b-leaf-best.b-leaf-withsubject 
.b-leaf-actions-cancel_promo,.b-leaf-best.b-leaf-withsubject .b-leaf-actions-promote{bottom:38px}.b-leaf-controls{visibility:visible;margin:0;padding:0;display:none}.b-leaf-controls:after,.b-leaf-controls:before{display:table;border-collapse:collapse;content:""}.b-leaf-controls:after{clear:both}#js 
.b-leaf-controls{visibility:hidden}#js .b-grove-hover .b-leaf:hover .b-leaf-controls,#js 
.b-leaf-hover .b-leaf-controls,.b-tree-best .b-leaf .b-controls-cancel_best{visibility:visible}
.b-leaf-controls-item{float:left;width:24px;height:24px;margin:0 7px 0 0;padding:0}
.b-leaf-controls-item-checkbox,.b-leaf-controls-item:empty{display:none}.b-tree-best .b-leaf-actions-promote{visibility:hidden}#js .b-grove-hover .b-leaf-collapsed:hover .b-leaf-actions-check,#js .b-leaf-collapsed .b-leaf-header .b-leaf-actions,#js .b-leaf-hover.b-leaf-collapsed .b-leaf-actions-check{visibility:visible}.b-leaf-article{line-height:1.4}.b-leaf-article::after{content:"";display:table;border-collapse:collapse;clear:both}.b-leaf-article IMG:not(.emoji){height:auto!important;max-width:100%;max-height:2048px}.b-leaf-article EMBED,.b-leaf-article OBJECT{width:100%;max-width:640px}.b-leaf-article IFRAME{max-width:100%}.b-leaf-article IFRAME:-webkit-full-screen{width:auto;max-width:none}
.b-leaf-status{margin:0}.b-leaf-footer{padding:7px 0 0}.b-leaf-withsubject .b-leaf-username{margin:1px 0 2px}.b-leaf-withsubject .b-leaf-header .b-leaf-actions,.b-leaf-withsubject .b-leaf-meta{margin-bottom:3px}.b-leaf-collapsed,.b-tree-twig:first-child .b-leaf .b-leaf-collapsed{display:-webkit-inline-flex;display:-ms-inline-flexbox;display:inline-flex;margin:0 0 6px;padding:0;line-height:1.4em}
.b-leaf-collapsed .b-leaf-inner{position:relative;float:left;display:-webkit-flex;display:-ms-flexbox;display:flex;-webkit-align-items:center;-ms-flex-align:center;align-items:center;padding:2px 0;min-width:150px;white-space:nowrap;-webkit-flex-wrap:wrap;-ms-flex-wrap:wrap;flex-wrap:wrap}.b-leaf-collapsed .b-leaf-createdtime,.b-leaf-collapsed .b-leaf-editedtime,.b-leaf-collapsed .b-leaf-ipaddr,.b-leaf-collapsed .b-leaf-userpic{display:none}
.b-leaf-collapsed .b-leaf-header{width:auto;float:left;margin:0;background:0 0;-webkit-filter:none;filter:none}.b-leaf-collapsed .b-leaf-header:after,.b-leaf-collapsed .b-leaf-header:before{display:none;content:""}.b-leaf-collapsed .b-leaf-details{float:left;padding:0}
.b-leaf-collapsed .b-leaf-subject{float:left;margin:0 .9em 0 0;line-height:18px;font-size:.875rem;font-weight:400}.b-leaf-collapsed .b-leaf-subject-link:active,.b-leaf-collapsed .b-leaf-subject-link:hover,.b-leaf-collapsed .b-leaf-subject-link:link,.b-leaf-collapsed .b-leaf-subject-link:visited{pointer-events:auto}.b-leaf-collapsed .b-leaf-subject-link:link{color:#00A3D9}
.b-leaf-collapsed .b-leaf-subject-link:visited{color:#007399}.b-leaf-collapsed .b-leaf-subject-link:active,.b-leaf-collapsed .b-leaf-subject-link:hover{color:#0086B3}.b-leaf-collapsed .b-leaf-username{float:left;margin:0 .9em 0 0;font-size:1em;line-height:1.2}.b-leaf-collapsed .b-leaf-meta{float:left;margin:0 1em 0 0;line-height:1.3em;color:#000}.b-leaf-collapsed .b-leaf-shorttime{display:inline}
.b-leaf-collapsed .b-leaf-article,.b-leaf-collapsed .b-leaf-controls{display:none}.b-leaf-collapsed .b-leaf-footer{float:left;margin:0;padding:0;line-height:1.3em}.b-leaf-collapsed .b-leaf-actions{display:-webkit-flex;display:-ms-flexbox;display:flex;float:left;margin:0;line-height:1.4em}#js .b-leaf-collapsed .b-leaf-actions-collapse,.b-leaf-collapsed .b-leaf-actions-item{display:none}
.b-leaf-collapsed .b-leaf-actions:after,.b-leaf-collapsed .b-leaf-actions:before{display:none;content:""}
.b-leaf-collapsed .b-leaf-footer-actions .b-leaf-actions-new{-webkit-align-items:center;-ms-flex-align:center;align-items:center}#js .b-leaf-collapsed .b-leaf-actions-expand,#js .b-leaf-collapsed .b-leaf-actions-item-reaction-stats{display:-webkit-flex;display:-ms-flexbox;display:flex;float:left;margin-right:0}
.b-leaf-collapsed .b-leaf-actions-expand A{display:inline}#js .b-leaf-collapsed .b-leaf-actions-item-reaction-stats{margin-left:.5em;margin-right:1em}#js .b-leaf-collapsed .b-leaf-actions-item-reaction-stats[data-reactions-count="0"],#js .b-leaf-collapsed .b-leaf-actions-permalink{display:none}.b-leaf-collapsed .b-leaf-actions-permalink{display:inline;margin-right:0}.b-leaf-collapsed .b-leaf-actions-permalink A{display:inline}.b-leaf-collapsed .b-leaf-actions-check{display:inline;visibility:visible;margin-left:5px;margin-right:1em}
.b-grove-3comments .b-leaf-collapsed .b-leaf-actions-check,.b-leaf-collapsed .b-leaf-actions-label-text{display:none}
.b-leaf-frozen .b-leaf-header,.b-leaf-screened .b-leaf-header,.b-leaf-spammed .b-leaf-header{background:#BDCDD4}
.b-leaf-screened .b-leaf-article,.b-leaf-spammed .b-leaf-article{color:#BFBFBF}
.b-leaf-collapsed.b-leaf-frozen .b-leaf-header,.b-leaf-collapsed.b-leaf-screened .b-leaf-header,.b-leaf-collapsed.b-leaf-spammed .b-leaf-header{background:0 0}.b-leaf-collapsed.b-leaf-screened .b-leaf-meta,.b-leaf-collapsed.b-leaf-screened .b-leaf-username,.b-leaf-collapsed.b-leaf-spammed .b-leaf-meta,.b-leaf-collapsed.b-leaf-spammed .b-leaf-username{color:#CCC}
.b-leaf-clipped{padding:0;margin:0 0 5px}.b-leaf-clipped.b-leaf-collapsed .b-leaf-inner{display:block;white-space:normal}
.b-leaf-clipped .b-leaf-cheader{display:block;padding:7px 12px;background:#EBF0F2}.b-leaf-clipped.b-leaf-selected .b-leaf-cheader{background:#F0F2EB}.b-leaf-clipped.b-leaf-frozen .b-leaf-cheader{background:#BDCDD4}
.b-leaf-clipped .b-leaf-cheader:after,.b-leaf-clipped .b-leaf-cheader:before{display:table;border-collapse:collapse;content:""}
.b-leaf-clipped .b-leaf-cheader:after{clear:both}.b-leaf-clipped .b-leaf-status{float:left;margin:0 20px 0 0;font-weight:400;font-style:italic}
.b-leaf-clipped .b-leaf-controls{float:left;margin:-3px 13px 0 0;clear:none;visibility:hidden}
.b-leaf-clipped.b-leaf-selected .b-leaf-controls,.b-leaf-clipped:hover .b-leaf-controls{visibility:visible}
.b-leaf-clipped .b-leaf-cheader .b-leaf-actions{float:left;visibility:hidden}#js .b-leaf-collapsed.b-leaf-selected .b-leaf-actions-check,#js .b-leaf-deleting .b-leaf-controls,#js .b-leaf-deleting .b-leaf-header .b-leaf-actions,#js .b-leaf-editing .b-leaf-controls,#js .b-leaf-editing .b-leaf-header .b-leaf-actions,#js .b-leaf-expanding.b-leaf-collapsed .b-leaf-actions-check,#js .b-leaf-herbarium .b-leaf-controls,#js .b-leaf-herbarium .b-leaf-header .b-leaf-actions,#js .b-leaf-processing .b-leaf-header .b-leaf-actions,#js .b-leaf-selected .b-leaf-controls,#js .b-leaf-selected .b-leaf-header .b-leaf-actions,.b-leaf-clipped.b-leaf-selected .b-leaf-cheader .b-leaf-actions,.b-leaf-clipped:hover .b-leaf-cheader .b-leaf-actions{visibility:visible}.b-leaf-clipped .b-leaf-actions-check{margin-top:3px}
.b-leaf-clipped.b-leaf-collapsed .b-leaf-footer{margin:0}.b-leaf-editing{margin:0 0 5px}
.b-leaf-editing .b-controls-edit .b-controls-bg{background-position:-10px -758px}.b-leaf-editing .b-leaf-article,.b-leaf-editing .b-leaf-footer{display:none}#js .b-leaf-processing .b-leaf-controls{visibility:visible;padding:0 27px 0 0;background:url(/img/preloader/preloader-blue-blue.gif?v=16423) 100% 50% no-repeat}#js .b-grove-showspam .b-leaf-spammed.b-leaf-processing .b-leaf-controls,#js .b-leaf-frozen.b-leaf-processing .b-leaf-controls,#js .b-leaf-screened.b-leaf-processing .b-leaf-controls{background:url(/img/preloader/preloader-blue-gray.gif?v=16423) 100% 50% no-repeat}#js .b-leaf-selected.b-leaf-processing .b-leaf-controls{background:url(/img/preloader/preloader-blue-yellow.gif?v=16423) 100% 50% no-repeat}#js .b-leaf-clipped.b-leaf-processing .b-leaf-controls{background:url(/img/preloader/preloader-blue-lblue.gif?v=16423) 100% 50% no-repeat}#js .b-leaf-poster.b-leaf-processing .b-leaf-controls{background:url(/img/preloader/preloader-blue-violet.gif?v=36328) 100% 50% no-repeat}.b-leaf-expanding .b-leaf-actions-expandchilds{padding-right:30px;background:url(/img/preloader/preloader-disc-blue-white-16.gif?v=39502) 100% 50% no-repeat}.b-leaf-expanding.b-leaf-collapsed .b-leaf-inner{padding-right:35px}
.b-leaf-expanding.b-leaf-collapsed.b-leaf-selected .b-leaf-inner{background:url(/img/preloader/preloader-blue-yellow.gif?v=16423) 100% 50% no-repeat}.b-leaf-deleting .b-controls-delete .b-controls-bg{background-position:-10px -406px}.b-leaf-collapsed.b-leaf-selected,.b-leaf-collapsed.b-leaf-selected .b-leaf-inner,.b-leaf-selected .b-leaf-header{background:#F0F2EB}.b-leaf-collapsed.b-leaf-selected .b-leaf-header{background:0 0}.b-leaf-modereply{margin:0}.b-leaf-commenting{margin-bottom:20px}.b-leaf-seemore{margin:0 0 20px;padding:0}.b-leaf-seemore .b-leaf-inner{display:inline-block;min-width:0}.b-leaf-seemore-expand,.b-leaf-seemore-from,.b-leaf-seemore-more{margin:0 1em 0 0}.b-leaf-seemore-more{position:relative;font-size:.875rem;letter-spacing:normal}
.b-leaf-seemore-more:after{display:none;content:" ";position:absolute;bottom:-12px;left:20px;z-index:1;font-size:0;line-height:0;width:0;border-top:10px solid transparent;border-top:10px solid rgba(255,255,255,.01);border-bottom:10px solid transparent;border-bottom:10px solid rgba(255,255,255,.01);border-left:10px solid #EBF0F2;-webkit-transform:rotate(22deg);-ms-transform:rotate(22deg);transform:rotate(22deg)}
.b-watering-outer:after,.b-watering-user:after,.b-watering:after,.b-xylem-cells:after,.b-xylem-cells:before,.b-xylem:after,.b-xylem:before{border-collapse:collapse;content:""}.b-watering-fields,.b-watering-user-login-user .b-input{width:100%}
.b-singlepost .b-leaf-seemore-more A,.b-singlepost .b-leaf-seemore-more A:active,.b-singlepost .b-leaf-seemore-more A:hover,.b-singlepost .b-leaf-seemore-more A:link,.b-singlepost .b-leaf-seemore-more A:visited{position:relative;z-index:2;padding:4px 8px;border-bottom:0;border-radius:5px;background:#EBF0F2;color:#00A3D9;text-decoration:none}
.b-leaf-seemore-from{margin-right:.7em}.b-leaf-seemore-users{margin:0 1em 0 0}.b-leaf-seemore-expand{text-transform:uppercase;letter-spacing:.05em;font-family:ProximaNova,sans-serif;font-weight:600;font-size:.875rem}.b-leaf-seemore.b-leaf-expanding .b-leaf-inner{padding-right:20px}.b-leaf-seemore.b-leaf-expanding .b-leaf-inner.svgpreloader:after{display:block}
.b-leaf-cursor{margin-left:-10px;padding-left:7px;border-left:3px solid #FBE5B3}.b-leaf-poster:not(.b-leaf-selected):not(.b-leaf-screened):not(.b-leaf-spammed):not(.b-leaf-frozen) .b-leaf-header,.b-leaf-poster:not(.b-leaf-selected):not(.b-leaf-screened):not(.b-leaf-spammed):not(.b-leaf-frozen).b-leaf-collapsed{background:#E3F3FA}.b-leaf-poster:not(.b-leaf-selected):not(.b-leaf-screened):not(.b-leaf-spammed):not(.b-leaf-frozen)
.b-leaf-collapsed .b-leaf-header{background:0 0}.b-leaf-poster.b-leaf-collapsed .b-leaf-header{padding:0 5px}
.b-leaf-new .b-leaf-footer .b-leaf-actions-new{display:-webkit-inline-flex;display:-ms-inline-flexbox;display:inline-flex;-webkit-align-items:center;-ms-flex-align:center;align-items:center}.b-leaf-collapsed.b-leaf-new .b-leaf-actions-new{display:inline;float:left;margin-right:0;margin-left:1em}
.b-leaf-collapsed.b-leaf-new .b-leaf-footer .b-leaf-actions-new,.b-watering{display:none}
.b-leaf-collapsed.b-leaf-new .b-thisisnew{vertical-align:2px}.b-leaf-new .b-leaf-seemore-more A,.b-leaf-new .b-leaf-seemore-more A:active,.b-leaf-new .b-leaf-seemore-more A:hover,.b-leaf-new .b-leaf-seemore-more A:link,.b-leaf-new .b-leaf-seemore-more A:visited{background:#FFF0A6}.b-watering{overflow:visible!important;position:relative;max-width:970px;margin:0;padding:0;border:0}
.b-watering:after{display:table;clear:both}
.b-watering-show{display:block}
.b-watering-wrapper{overflow:hidden;position:relative;margin:5px 0 30px -20px;padding:20px 35px 20px 20px;border-radius:3px;border:1px solid #DAE3E6;box-sizing:border-box;background:#FFF}.b-msgsystem-errorbox{margin-top:35px}.b-xylem .b-msgsystem-errorbox{margin-top:0}

.b-singlepost-wrapper,.b-tree,.b-xylem{margin-left:16px;margin-right:16px}
.b-xylem{position:relative;margin:0 30px;padding:20px 0 30px;text-align:center}
.b-xylem:after,.b-xylem:before{display:table}.b-xylem:after{clear:both}.b-grove-talkpage .b-xylem{padding-top:0}
.b-xylem-first{border-top:1px solid #DAE3E6}.b-grove-3comments .b-xylem{display:none}.b-grove-3comments .b-xylem-first{display:block}.b-xylem .b-pseudo,.b-xylem .b-pseudo:hover{text-decoration:none}
.b-xylem-cells{margin:0;padding:0;list-style:none}
.b-xylem-cells:after,.b-xylem-cells:before{display:table}.b-xylem-cells:after{clear:both}
.b-xylem-cell{margin:0}.b-xylem-cell-add{float:left;width:30%;text-align:left}
.b-xylem-cell-amount{float:left;width:40%}.b-grove-showspam .b-xylem-cell-amount,.b-xylem-nocomment 
.b-xylem-cell-amount,.b-xylem.active .b-xylem-cell-amount{float:left;width:40%;padding:0 0 0 30%}.b-xylem-cell-spam{float:right;width:29.9%;text-align:right}.b-xylem-cells+.b-pager{margin-top:1em}
.b-xylem-first.active .b-xylem-cell-add{position:relative;float:none;width:100%}.b-xylem-warning{position:relative;margin:0 0 30px;padding:25px 0;text-align:center}.s-horizon .b-xylem-warning{margin-right:-25px;margin-left:-25px;padding-right:25px;padding-left:25px}.s-lanzelot .b-xylem-warning{margin-right:-26px;margin-left:-26px;padding-right:26px;padding-left:26px}
.b-addcomment:active,.b-addcomment:hover,.b-addcomment:link,.b-addcomment:visited{position:relative;display:inline-block;margin:0;padding:0;border:0;text-decoration:none;text-transform:uppercase;font-family:ProximaNova,sans-serif;font-weight:600;font-size:.875rem;letter-spacing:.05em;color:#00A3D9}
.b-addcomment:active,.b-addcomment:hover{color:#5CB7D6}.b-addcomment-active:active,.b-addcomment-active:hover,.b-addcomment-active:link,.b-addcomment-active:visited,.b-xylem.active .b-addcomment:active,.b-xylem.active .b-addcomment:hover,.b-xylem.active .b-addcomment:link,.b-xylem.active .b-addcomment:visited{position:absolute;top:24px;left:0;z-index:2}
.b-addcomment-inner{margin:0}.b-addcomment-icon{display:none}
.b-spamcomments:active,.b-spamcomments:hover,.b-spamcomments:link,.b-spamcomments:visited{margin:0;padding:0;border:0;color:#00A3D9}
.b-spamcomments:active,.b-spamcomments:hover{color:#0086B3}
.b-spamcomments-active:active,.b-spamcomments-active:hover,.b-spamcomments-active:link,.b-spamcomments-active:visited{display:inline-block;margin:0;padding:0;border:0}
.yadirectwide{margin-bottom:24px;margin-left:21px;margin-right:21px}
.b-singlepost-footerbanner{display:none;margin:0 30px}@media all and (min-width:1500px){.b-singlepost-footerbanner{display:block}}
.b-massaction{padding-bottom:5px}.b-massaction-mobile,
.b-massaction-top{display:none}.b-massaction-top{margin-bottom:30px;border-bottom:1px solid #DAE3E6}
.b-massaction .b-flatbutton{margin:0 0 10px}.b-massaction .b-ljbutton{display:inline;position:static;min-height:0;margin:0;padding:0;vertical-align:baseline}
.b-flatbutton{background:#09C;color:#FFF}
.b-flatbutton[disabled]{opacity:.5;pointer-events:none}
.b-massaction-checkall {display:none;}
.b-pager-pages,.b-pager-pages .b-pager-page{text-align:center;display:inline-block;padding:12px 20px;font-size:26px;}
.b-pager-pages,.b-pager-pages .b-pager-page .A{border: 1px solid #666666; text-decoration: none;}
.b-pager-shortcut{display:none}
.b-pager-next .b-pager-shortcut,.b-pager-nopages .b-pager-pages,.b-pager-nopages .b-pager-prev .b-pager-shortcut,.b-pager-nopages .b-pager-prev BR{display:none}
.b-pager-shortcut,.b-pager-nopages .b-pager-pages,.b-pager-nopages .b-pager-prev .b-pager-shortcut,.b-pager-nopages .b-pager-prev BR{display:none}
.b-pager-shortcut,.b-pager-nopages .b-pager-pages,.b-pager-nopages .b-pager-prev .b-pager-shortcut,.b-pager-nopages .b-pager-prev BR{display:none}
"""

# ==============================================================================
# DECOUPLED BUSINESS LOGIC FUNCTIONS
# ==============================================================================

def extract_urls_from_excel(excel_file_path: Path | str) -> list[str]:
    wb = load_workbook(excel_file_path)
    ws = wb.active
    if ws is None:
        raise ValueError("No active worksheet found in the Excel file.")

    return [cell.value for cell in ws['H'][1:] if cell.value]

def extract_status_from_excel(excel_file_path: Path | str) -> dict[str, str]:
    wb = load_workbook(excel_file_path)
    ws = wb["Posts-01"] if "Posts-01" in wb.sheetnames else None
    if ws is None:
        raise ValueError("No status sheet found in the Excel file.")

    # status is dict with key as post url and value as status
    statuses = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        url = row[0]  # Column A (index 0)
        status = row[1]  # Column B (index 1)
        if url and status:
            statuses[url] = status
    return statuses

def parse_url_target(url: str) -> tuple[str, str]:
    """
    Parses a LiveJournal post URL to extract (username, post_filename).
    """
    # Check for pattern https://username.livejournal.com/123.html or similar
    match = re.search(USERNAME_PATTERN, url)
    if match:
        username = match.group("user").replace('-', '_')
        post_id = match.group("post_id")
        if post_id:
            if username.startswith("_") or username.endswith("_"):
                user_type = match.group("type")
                return username, user_type + '-' + username.replace('_', '-') + '-' + post_id
            return username, username.replace('_', '-') + '-' + post_id

    # Fallback
    filename = url.rstrip("/").split("/")[-1]
    if filename.endswith(".html"):
        filename = filename.replace(".html", "")
    return "single_posts", filename

def excel_status(url: str, results: dict, tracker: ProgressTracker) -> str:
    status = results["status"].get(url)
    if status == "Saved" or (status is None and tracker.get_status(url) == "saved"):
        return "Saved"
    if status is None:
        status = tracker.get_status(url)
        if status == "failed":
            status = (tracker.data.get("items", {}).get(url) or {}).get("last_error") or "Unknown"
    return f"Failed: {status or 'Unknown'}"

class LJPost:
    has_checked_login = False
    logged_in_user = None

    def __init__(self, page: Page, url: str):
        self.comments: list[str] = []
        self.page: Page = page
        self.url: str = url
        self.username, self.post_filename = parse_url_target(url)
        self.title: str = "No Subject"
        self.page_count = 1
        self.post_html = ""
        self.metadata: dict[str, str] = {}

    async def _extract_html(self, selector: str) -> str:
        loc = self.page.locator(selector)
        return await loc.first.inner_html() if await loc.count() > 0 else ""

    async def _expand_comments(self) -> None:
        """Expands all comments by clicking 'See More' buttons."""
        more_btn = self.page.locator('.b-leaf-seemore-more, .b-leaf-collapsed .b-leaf-actions-expand a')
        try:
            await self.page.wait_for_selector('.b-leaf-seemore-more, .b-leaf-collapsed .b-leaf-actions-expand a', timeout=5000)
        except Exception:
            update_status("No 'See More' buttons found.")
            return
        while await more_btn.count() > 0:
            curr_button = more_btn.first
            try:
                await curr_button.click(timeout=7500)
            except Exception as e:
                if await more_btn.count() > 0:
                    print(f"Warning: Failed to click 'See More' button: {e}")
        await self.page.wait_for_timeout(5000)

    async def load(self, delay_s=5.0, index=1) -> None:
        """Navigates to the post URL."""
        if self.page_count == 1:
            update_status(f"Loading post: {self.url}")
        else:
            update_status(f"Loading post: {self.url} ({index}/{int(self.page_count)})")
        delay = delay_s * 1000
        target_url = f"{self.url}?s2id=46580551" + (f"&page={index}" if index > 1 else "")
        await self.page.goto(target_url, wait_until="domcontentloaded")
        await self.page.wait_for_timeout(delay * 2)

        if not LJPost.has_checked_login:
            LJPost.has_checked_login = True
            try:
                LJPost.logged_in_user = await get_logged_in(self.page)
                if LJPost.logged_in_user:
                    print(f"    [bold $success]✓[/bold $success] [dim]Logged in as {LJPost.logged_in_user}[/dim]")
                else:
                    print("    [bold $warning]⚠[/bold $warning] [dim]Not logged in! Some content may be restricted.[/dim]")
            except Exception as e:
                print(f"    [bold $warning]⚠[/bold $warning] [dim]Failed to extract login info:[/dim] {e}")

        body = await self.page.locator("body").inner_html()

        if "Suspended Journal" in body:
            raise SuspendedException(f"Account was suspended!")
        if "Deleted Post" in body:
            raise DeletedException(f"Post has been deleted!")

        await self.page.wait_for_load_state("load")

        comment_count = await self.page.locator('.js-amount').first.text_content() if await self.page.locator(
            '.js-amount').count() > 0 else None
        if "Comments for this post were disabled" in body:
            comment_count = 0
            return
        if index == 1:
            self.page_count = await self.page.locator("li.b-pager-page").count() / 2.0 or 1

        await self.page.wait_for_timeout(delay)
        update_status(f"Expanding comments for post: {self.url} ({index}/{int(self.page_count)})")
        await self._expand_comments()
        await self.page.wait_for_timeout(delay)

    async def _extract_footer(self) -> str:
        try:
            loc = self.page.locator('.b-singlepost-prevnext')
            if await loc.count() > 0:
                footer_el = await loc.inner_html()
                footer_el = re.sub(
                    r'<a href="\S+?/(\d+\.html)".+?"></a>(.+?)<h4 class="b-nav-posts__title">(\w+?) post</h4>\s*<p(.*?)>(.+?)</p>',
                    r'\2<h4 class \"b-nav-posts__title\"><a href="./\1" class="b-nav-posts__link" target="_self">\3 post</a></h4>'
                    r'<p\4><a href="\1" class="b-nav-posts__link" target="_self">\5</a></p>',
                    footer_el)

                if footer_el:
                    return "<div prev-next-nav>" + footer_el + "</div></body>\n</html>"
        except Exception:
            pass
        return ""

    async def append_comments(self) -> None:
        self.comments.append(await self._extract_html('.b-tree-root'))

    async def render_html(self, username) -> str:
        pagination = await self._extract_html('.b-pager--showpages') if self.page_count >= 5 else ""
        # change hrefs
        def _pag_sub(match):
            href = match.group(1)
            if "page=" in href:
                page_num = re.search(r"page=(\d+)", href)
                if page_num:
                    return f'href="{username}-{self.url.split("?")[0].rstrip(".html/").split("/")[-1]}&page={page_num.group(1)}.html"'
            return f'href="{username}-{self.url.split("?")[0].rstrip(".html/").split("/")[-1]}.html"'
        pagination = re.sub(r'href="([^"]+)"', _pag_sub, pagination)
        footer = await self._extract_footer()

        return f"{self.post_html}{''.join(self.comments)}{pagination}{footer}"

    async def fetch_post_html(self) -> None:
        title_el = self.page.locator('.b-singlepost-title')
        self.title = await title_el.inner_text() if await title_el.count() > 0 else "No Subject"

        cc_el = await self._extract_html('.js-amount')
        comment_count = cc_el.strip().split(" ")[0] if cc_el else "0"

        header = f"<!DOCTYPE html><head><meta charset='UTF-8'><title>{self.title}</title><style>{CUSTOM_CSS}</style></head><body>"
        about = await self._extract_html('.b-singlepost-about')
        content = await self._extract_html('.b-singlepost-wrapper')

        self.post_html = f"{header}{about}{content}\n<br><h3>{comment_count} Comment(s)</h3>"
    async def save_to_file(self, output_dir: Path, filename_index=None) -> Path:

        filename = self.post_filename
        if filename_index is not None:
            filename += f"&page={filename_index}.html"
        else:
            filename += ".html"

        save_path = Path(output_dir) / self.username / filename
        save_path.parent.mkdir(parents=True, exist_ok=True)
        with open(save_path, "w", encoding="utf-8") as f:
            f.write(await self.render_html(self.username))

        print(f"    [$text-success]✔ Saved post to: {save_path}[/$text-success]")

        return save_path


async def _process_single_post(page: Page, post_url: str, output_path: Path, delay: float) -> list[Path]:
    """Loads, extracts, renders, and saves a single post."""
    post = LJPost(page, post_url)
    jitter = delay * random.uniform(0.5, 1.5)
    written: list[Path] = []

    try:
        await post.load(delay_s=jitter)
        await post.fetch_post_html()
        await post.append_comments()

        if "page=" in post_url:
            print(f"    Warning: Post URL contains 'page=' parameter. Only that page will be saved.")
            page_num = re.search(r"page=(\d+)", post_url)
            written.append(await post.save_to_file(output_path, filename_index=int(page_num.group(1)) if page_num else None))
            return written
        if post.page_count < 5:
            if post.page_count > 1:
                for page_num in range(2, int(post.page_count) + 1):
                    await post.load(delay_s=jitter, index=page_num)
                    await post.append_comments()
            written.append(await post.save_to_file(output_path))
        else:
            written.append(await post.save_to_file(output_path, filename_index=1))
            for page_num in range(2, int(post.page_count) + 1):
                post.comments = []  # Reset comments for each page
                await post.load(delay_s=jitter, index=page_num)
                await post.append_comments()
                written.append(await post.save_to_file(output_path, filename_index=page_num))
    except (DeletedException, SuspendedException) as ve:
        print(f"    [bold $text-error]✗ {ve}[/bold $text-error]")
        raise
    except Exception as e:
        error_type = e.__class__.__name__
        print(f"    [bold $text-error]✗  Error processing post {post_url}: {error_type}[/bold $text-error]")
        raise

    return written





async def save_posts(page: Page, posts: list[str], output_dir: Path, delay: float = 0.0,
                     tracker: ProgressTracker | None = None, progress_path: Path | None = None) -> dict:
    """
    Scrapes and archives a list of LiveJournal posts to disk as HTML documents.
    Excel loading is decoupled and handled separately in the caller.

    Args:
        page: Playwright Page instance.
        posts: List of post URLs to scrape.
        output_dir: Target output directory path.
        delay: Seconds to sleep between page fetches to avoid rate limits.
        tracker: Optional progress tracker to update during the scraping process.
        progress_path: Optional path to save the progress tracking data.

    Returns:
        dict: A summary dictionary (success_count, failed_urls, total).
    """

    results = {
        "status": {},
        "total": len(posts)
    }
    initial_failed = []

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    LJPost.has_checked_login = False

    todo_set = set(tracker.get_todo()) if tracker else None
    if not todo_set:
        # check for inventory file and load it if it exists (file ending with "-InventorySheet.xlsx")
        inventory_files = list(output_path.glob("*-InventorySheet.xlsx"))
        if inventory_files:
            inventory_file = inventory_files[0]
            print(f"Found inventory file: {inventory_file}. Checking status.")

            statuses = extract_status_from_excel(inventory_file)
            # if keys in posts are not the same as the keys in statuses, we should warn the user and skip the account
            # missing_posts = [post for post in posts if post not in statuses]
            # if missing_posts:
            #     print(f"Warning: The following posts are missing from the inventory file and will be skipped:")
            #     for post in missing_posts:
            #         print(f"  - {post}")
            #     posts = [post for post in posts if post in statuses]
        todo_set = set(posts)

    update_status(f"Saving {len(posts)} post(s)")
    for idx, post_url in enumerate(posts, start=1):
        if tracker:
            if post_url not in todo_set:
                # Either already saved/deleted/suspended/skipped, or hit max_attempts
                # Mirror the tracker status into results so Excel/reporting stays consistent
                results["status"][post_url] = tracker.get_status(post_url) or "Skipped"
                continue
        else:
            # old behavior: process everything
            pass

        update_status(f"Saving post(s)... ({idx}/{len(posts)})")
        print(f"[{idx}/{len(posts)}] Scraping post: {post_url}")

        if tracker:
            tracker.mark_in_progress(post_url)  # MUST happen before doing work

        try:
            paths = await _process_single_post(page, post_url, output_path, delay)
            if tracker:
                tracker.mark_done(post_url, output_files=[str(p) for p in paths])
            results["status"][post_url] = "Saved"
        except (DeletedException, SuspendedException) as ve:
            if tracker:
                status = "deleted" if isinstance(ve, DeletedException) else "suspended"
                tracker.mark_terminal(post_url, status)
            results["status"][post_url] = ve.__class__.__name__
            continue  # never retry these
        except Exception as err:
            if tracker:
                tracker.mark_failed(post_url, err)
            results["status"][post_url] = err.__class__.__name__
            # Don't append to initial_failed blindly if tracker is managing retries
            if not tracker:
                initial_failed.append(post_url)
            # if tracker exists, we'll let get_todo() pick it up on retry pass

    # Retry pass for failed posts
    if tracker or initial_failed:
        if tracker:
            # Do a second pass for anything that became todo (failed with retries left)
            todo_set = set(tracker.get_todo())
            if todo_set:
                print("\n[bold $text-warning]=== Retrying Failed Posts ===[/bold $text-warning]\n")
                retry_delay = delay * 1.5 if delay > 0 else 2.0
                for idx, post_url in enumerate(posts, start=1):
                    if post_url not in todo_set:
                        continue
                    print(f"[$text-warning][{idx}/{len(posts)}] Retrying post: {post_url}...[/$text-warning]")
                    tracker.mark_in_progress(post_url)
                    try:
                        paths = await _process_single_post(page, post_url, output_path, retry_delay)
                        tracker.mark_done(post_url, output_files=[str(p) for p in paths])
                        print(f"    [bold $text-success]✓ Retry successful for {post_url}![/bold $text-success]")
                        results["status"][post_url] = "Saved"
                    except (DeletedException, SuspendedException) as ve:
                        status = "deleted" if isinstance(ve, DeletedException) else "suspended"
                        tracker.mark_terminal(post_url, status)
                        results["status"][post_url] = ve.__class__.__name__
                    except Exception as err:
                        tracker.mark_failed(post_url, err)
                        results["status"][post_url] = err.__class__.__name__
                        print(
                            f"    [bold $text-error]✗ Retry failed again for {post_url}: {err.__class__.__name__}[/bold $text-error]")
        else:
            print("\n[bold $text-warning]=== Retrying Failed Posts ===[/bold $text-warning]\n")
            retry_delay = delay * 1.5 if delay > 0 else 2.0
            for idx, post_url in enumerate(initial_failed, start=1):
                update_status(f"Retrying failed post: {post_url} ({idx}/{len(initial_failed)})")
                print(f"[$text-warning][{idx}/{len(initial_failed)}] Retrying post: {post_url}...[/$text-warning]")
                try:
                    await _process_single_post(page, post_url, output_path, retry_delay)
                    results["status"][post_url] = "Saved"
                    print(f"    [bold $text-success]✓ Retry successful for {post_url}![/bold $text-success]")
                except ValueError as ve:
                    print(f"    [bold $text-error]✗ Retry failed for {post_url}: {ve}[/bold $text-error]")
                except Exception as err:
                    error_type = err.__class__.__name__
                    if error_type not in ["DeletedException", "SuspendedException"]:
                        print(f"    [bold $text-error]✗ Retry failed again for {post_url}: {error_type}[/bold $text-error]")
                    results["status"][post_url] = error_type

    failed_urls = [url for url, status in results["status"].items() if
                    status not in ["Saved", "DeletedException", "SuspendedException"]]
    if failed_urls:
        print(f"\n[bold $text-error]Failed to save {len(failed_urls)} post(s) after retry:[/bold $text-error]")
        for url in failed_urls:
            print(f"  - {url}")

    update_status("")
    return results


class LJInventory:
    def __init__(self, excel_file_path):
        self.username = "unknown"
        self.wb = load_workbook(excel_file_path)

    async def get_posts(self) -> list[str]:
        """Extracts post URLs from the Excel file."""
        ws = self.wb.active
        if ws is None:
            raise ValueError("No active worksheet found in the Excel file.")

        self.username = ws.title.removesuffix("-01")
        return [cell.value for cell in ws['H'][1:] if cell.value]

    async def create_posts_tab(self, output_path, statuses: list[str]) -> None:
        """Creates a new tab in the Excel file with the extracted post URLs and their statuses."""
        ws = self.wb.active
        if ws is None:
            raise ValueError("No active worksheet found in the Excel file.")

        # Create a new sheet for posts
        if "Posts-01" in self.wb.sheetnames:
            posts_ws = self.wb["Posts-01"]
            self.wb.remove(posts_ws)
        posts_ws = self.wb.create_sheet(title="Posts-01")

        # Write headers
        posts_ws.append(["Links", "Status"])

        # Extract URLs from column H and write to the new sheet
        for i, cell in enumerate(ws['H'][1:], start=2):
            if cell.value:
                posts_ws.append([cell.value, statuses[i - 2] if i - 2 < len(statuses) else ""])

        print(f'Saving to {output_path}')
        # Save the workbook
        self.wb.save(output_path / f"{self.username}-InventorySheet.xlsx")

# ==============================================================================
# CLI RUNNER ENTRY POINT
# ==============================================================================

async def main_async(target=None, settings=None):
    settings = settings or {}
    target = target or (sys.argv[1] if len(sys.argv) > 1 else "")

    update_status("Initializing...")

    posts = []
    inventory = None

    output_dir = Path("output_posts")
    output_dir.mkdir(parents=True, exist_ok=True)

    if target.endswith(".xlsx"):
        try:
            inventory = LJInventory(target)
            posts = await inventory.get_posts()
            output_dir = Path(output_dir) / (inventory.username if inventory else "single_posts")
            print(f"[bold $success]Found {len(posts)} posts from Excel file: {target} -> Saving under folder: {output_dir}[/bold $success]")
        except Exception as e:
            print(f"[bold red]Error loading Excel file '{target}': {e}[/bold red]")
    elif target.endswith(".txt"):
        try:
            lines = Path(target).read_text(encoding="utf-8").splitlines()
            for line in lines:
                line = line.strip()
                if line.startswith(("http://", "https://")):
                    posts.append(line)
        except Exception as e:
            print(f"[bold red]Failed to read input file {target}: {e}[/bold red]")
            sys.exit(1)
    elif target.startswith(("http://", "https://")):
        posts = [target]
        print(f"[bold $text-success]Saving single post URL: {target} -> Saving under folder: {output_dir}[/bold $text-success]\n")
    else:
        print(f"[bold $text-error]Invalid target '{target}'. Please specify a post URL, a .xlsx file, or a .txt file containing URLs.[/bold $text-error]")

    if not posts:
        print("[bold $text-error]No post URLs found to save.[/bold $text-error]")
        return

    # Setup tracker for resume support
    input_type = "xlsx" if target.endswith(".xlsx") else "txt" if target.endswith(".txt") else "url" if target.startswith(("http://", "https://")) else "unknown"
    tracker = ProgressTracker(
        output_dir=output_dir,
        name="save_posts",
        input_type=input_type,
        input_path=target if input_type in ("xlsx", "txt") else None,
        input_posts=posts,
        max_attempts=3,
    )
    tracker.load_or_create()
    tracker.reset_stale_in_progress()

    todo = tracker.get_todo()
    if not todo:
        print("[bold $success]All posts already completed.[/bold $success]")
        if inventory and target.endswith(".xlsx"):
            # Sync Excel from tracker
            statuses = [excel_status(url, {"status": tracker.data.get("items", {}).get(url, {})}, tracker) for url in posts]
            await inventory.create_posts_tab(output_dir, statuses)
            print_status_counts(statuses)
        return

    update_status("Launching browser context...")
    async with async_playwright() as p:
        user_data_dir = str(settings.get("user_data_dir", DEFAULT_USER_DATA_DIR))
        headless = bool(settings.get("headless", True))
        delay = float(settings.get("delay", 5.0))
        batch_size = int(settings.get("batch_size", 1000))

        ctx = await launch_browser_with_fallback(
            p,
            user_data_dir=user_data_dir,
            headless=headless,
            args=["--disable-dev-shm-usage"]
        )

        try:
            page = ctx.pages[0] if ctx.pages else await ctx.new_page()

            results = await save_posts(
                page=page,
                posts=todo,
                output_dir=output_dir,
                delay=delay,
                tracker=tracker
            )

            success = [url for url, status in results["status"].items() if status == "Saved"]
            failed = [url for url, status in results["status"].items() if status not in ["Saved", "DeletedException", "SuspendedException"]]
            success_count = len(success)
            failed_count = len(failed)

            print(f"\n[bold]Saved {success_count} posts. Failed: {failed_count}[/bold]")

            if target.endswith(".xlsx") and inventory:
                output_path = output_dir
                statuses = [excel_status(url, results, tracker) for url in posts]
                await inventory.create_posts_tab(output_dir, statuses)
                print_status_counts(statuses)
                print(f"\n[bold]Updated Excel file {Path(target)} with post statuses.[/bold]")

            if failed_count == 0:
                print("[bold $text-success]All posts saved successfully! deleting progress tracker...[/bold $text-success]")
                tracker.delete()
            else:
                print("[bold $text-warning]Some posts failed to save. Progress tracker retained for retrying later.[/bold $text-warning]")

        finally:
            await ctx.close()
            update_status("Browser context closed.")
            if inventory and hasattr(inventory.wb, "close"):
                try:
                    inventory.wb.close()
                except Exception:
                    pass



def main_cli():
    try:
        asyncio.run(main_async())
    except KeyboardInterrupt:
        print("\n[bold red]Operation cancelled by user.[/bold red]")
        sys.exit(1)
    except Exception as e:
        if "AuthenticationError" in type(e).__name__:
            print(f"\n[bold red]❌ Error: Unable to download private photos/posts. {e}[/bold red]")
            print("[bold red]Please run 'lj-scraper --login' to authenticate first, or check your login session.[/bold red]")
            sys.exit(1)
        raise e


if __name__ == "__main__":
    main_cli()
