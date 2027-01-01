"""Render the local academic report and widescreen presentation with ReportLab."""
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import simpleSplit
from reportlab.lib.colors import HexColor
D=Path(__file__).resolve().parent
ink='#132940'
green='#00675E'
teal='#37D5B3'
blue='#345E95'
gray='#435D72'
white='#FFFFFF'
def box(x,y,w,h,color):
 c.setFillColor(HexColor(color));c.rect(x,H-y-h,w,h,fill=1,stroke=0)
def label(x,y,t,size=11,color=ink,font='Helvetica',align='left',limit=None):
 assert x>=0 and y<H and c.stringWidth(t,font,size)<=(limit or W-x-7),t
 c.setFont(font,size);c.setFillColor(HexColor(color))
 (c.drawString if align=='left' else c.drawCentredString)(x,H-y,t)
def para(t,size=12,gap=12,color=ink,font='Helvetica'):
 global y
 for line in simpleSplit(t,font,size,W-96):
  label(48,y,line,size,color,font)
  y+=size*1.42
 y+=gap
def sub(t):
 global y
 y+=5
 label(48,y,t,15,green,'Helvetica-Bold');y+=23
def page(k,title):
 global n,y
 if n: finish()
 n+=1
 box(0,0,W,8,green)
 label(48,48,'CONFLICT LAB     /     '+k.upper(),10,green,'Helvetica-Bold')
 label(490,48,'M16   /   %02d'%n,10,gray)
 label(48,97,title,25,ink,'Helvetica-Bold')
 y=138
def finish():
 assert y<790,(n,y)
 box(48,791,W-96,1,'#CBD9E1')
 label(48,810,'Conflict Lab     /     Academic project report                                      16 December 2026     /     Local edition',9,gray)
 c.showPage()
def rows(data,widths):
 global y
 assert sum(widths)<=500
 for i,row in enumerate(data):
  box(48,y-14,sum(widths),25,ink if not i else ('#E7F2F2' if i%2 else '#F3F6FA'))
  x=48
  for s,w in zip(row.split('|'),widths,strict=True):
   label(x+7,y+2,s,10,white if not i else ink,'Helvetica-Bold' if not i else 'Helvetica',limit=w-10)
   x+=w
  y+=25
 y+=18
def flow(lines):
 global y
 for row in lines:
  a,r,b=row.split('|')
  for x,t in [(48,a),(362,b)]:
   box(x,y-14,185,31,'#E2F1F0')
   label(x+92,y+5,t,11,ink,'Helvetica-Bold','center',177)
  label(297,y-3,r,10,green,'Helvetica','center',122)
  label(297,y+9,'---------------------------->',10,green,'Helvetica','center',120)
  y+=37
 y+=12
def code(t):
 global y
 for s in t.splitlines():
  box(48,y-13,499,18,'#EEF3F8')
  label(58,y,s,10,ink,'Courier',limit=482);y+=18
 y+=15
W,H=595,842
c=Canvas(str(D/'Report.pdf'),pagesize=(W,H),invariant=1)
c.setTitle('Conflict Lab | Structural conflict detection and local model assistance')
n=0
page('Software engineering research','Conflict Lab')
para('AST-based conflict detection and SLM-assisted resolution in multi-agent software development',20,24,green,'Helvetica-Bold')
sub('Abstract')
para('Two coding agents can make individually plausible changes that break a program when combined. This project compares a three-way text merge with a Python abstract syntax tree (AST) detector. It also tests whether supplying structural evidence helps a small language model (SLM) preserve both tasks.')
para('Across 60 synthetic cases, the detector flagged all 50 labeled conflicts. Git flagged 40. Ten variants of one provider rename explain the full difference. In a separate eight-response pilot, the unaided model passed all checks twice. The assisted model never passed all checks. These observations support showing dependency evidence to a reviewer. They do not establish that adding it to a prompt improves repairs.')
para('The labels received blind AI review. Independent human verification, formal evaluation and release approval remain pending.',12,20,green,'Helvetica-Bold')
sub('Reading guide')
rows(['Section|Page','Problem, requirements and use cases|2','Architecture, data flow and interactions|3-4','Classes and persistent records|5','Algorithms and decision rules|6','Study protocol and labeling|7','Detection and resolution results|8-9','Validity, next study and conclusions|10','References and evidence index|11'],[420,78])
page('01   /   Scope','When a clean merge breaks an import')
para('Suppose one agent renames a function and another adds a caller in a different file. A line-based merge can take both edits without conflict markers. The caller still needs the old name. A reviewer must decide which interface both changes should use. This is the failure that motivates the project.')
sub('Functional requirements and acceptance evidence')
rows(['ID|Requirement|Observable check','F1|Import a Python project|Verify the baseline and protection','F2|Isolate two editors|Separate branches, same initial commit','F3|Review generated edits|Inspect a proposal before any application','F4|Explain competing changes|Show symbols, rule IDs and both sources','F5|Assess a candidate|Record review and static validation','F6|Preserve research evidence|Export a report with a snapshot digest'],[39,207,250])
sub('Use cases by actor')
flow(['Project owner|configures|Protected baseline','Agent operator|reviews|Proposed file edits','Reviewer|investigates|Cross-file findings','Researcher|compares|Frozen pilot outcomes'])
para('The owner controls local storage. Approval of an agent edit writes only to its managed copy. A resolution decision and a merge preview are separate review steps. A reviewer may stop at any of them.')
sub('Operating requirements')
para('Use one local Windows server, bounded inputs, repeatable examples and verifiable exports. Keep credentials out of imports and distributions. The system targets Python and two agents. It offers no public hosting or unattended deployment.')
page('02   /   Design','System architecture and data flow')
sub('Runtime components')
flow(['Browser and Monaco|HTTP on loopback|FastAPI routers','FastAPI lifespan|owns|Worker and storage lock','Agent generation service|local request|Ollama','Review services|read snapshots|Managed Git folders','Application services|record events|SQLite'])
para('The browser selects the active project. The server checks paths and reads the stored workspace identities. One lifespan owns startup recovery. A second process must not recover active work. On interruption, the worker records a failed or cancelled task instead of replaying a generation.')
sub('Data flow from import to review')
flow(['Local folder or archive|filtered files|Managed original','Captured baseline|two copies|Agent A and B','Three snapshots|parsed trees|Structural deltas','Deltas and references|rule evaluation|Conflict report','Reviewed candidate|static checks|Validation evidence'])
para('A separate research path reads frozen cases and archived responses, checks digests, then builds tables and downloads. This keeps benchmark labels out of agent prompts. Reports offers fixed examples without an imported project.')
para('Ordinary mode permits explicit agent edits. The restricted demo server exposes only approved examples and analytics. Changing a browser URL alone cannot enforce this boundary.',11,10,green)
page('03   /   Interactions','Two review sequences')
sub('A. Propose a change')
rows(['Step|From|To|Message or effect','1|Operator|Agent API|Submit task for a chosen workspace','2|API|Worker|Persist task ID and schedule work','3|Worker|Context builder|Collect bounded project source','4|Worker|Ollama client|Acquire model lock and request edits','5|Client|Generation service|Return text for structured parsing','6|Worker|Result store|Save result and generation trace','7|Browser|Agent API|Fetch proposal and review each file'],[40,92,111,255])
para('The worker checks for cancellation while waiting for inference. A failed request does not authorize writing a file. Both agents can prepare context independently. Their model calls pass through one lock.')
sub('B. Decide whether to apply and inspect')
rows(['Step|From|To|Message or effect','1|Operator|Application API|Approve a specific reviewed task','2|Service|Workspace|Check target identity and source state','3|Service|Recovery store|Record the application and backup','4|Service|Managed copy|Apply allowed edits or recover','5|Reviewer|Conflict Center|Request fresh two-sided evidence','6|Reviewer|Validation Center|Inspect approved candidate checks'],[40,92,111,255])
para('If source state has changed, rebuild the proposal and review the new evidence. If recovery is required, preserve recovery files and stop writing. A completed model request and an applied edit have distinct records.')
page('04   /   Implementation','Classes and database relationships')
sub('Class diagram for generation')
flow(['CodingAgent|identity field|AgentIdentity','AgentTaskWorker|submits to|ThreadPoolExecutor','AgentGenerationService|client field|OllamaClient'])
para('CodingAgent is an immutable identity with name and display_name properties. AgentTaskWorker.submit schedules run_generation_task, which invokes AgentGenerationService.generate_edits. The client lists models and generates responses. The task function connects the worker and service.',11)
sub('Entity relationship diagram')
para('Each row follows a parent key to its children. The parent key is id except for generation results, which use task_id. The final two tables share the task identity.',11)
rows(['Parent|Children per parent|Child foreign key','projects|0..1 repositories|project_id','projects|0..* experiments|project_id','projects|0..* activity_logs|project_id (nullable)','repositories|0..1 baselines|repository_id','repositories|0..2 agent_workspaces|repository_id','repositories|0..* agent_commits|repository_id','agent_workspaces|0..* agent_commits|workspace_id','agent_workspaces|0..* agent_tasks|workspace_id','agent_tasks|0..1 agent_generation_results|task_id','agent_generation_results|0..1 agent_edit_applications|task_id'],[153,199,145])
para('A workspace is unique per repository and agent name. Commit identity is unique within a workspace. A partial unique index guards active tasks. A recorded application can be applying, applied, rolled back or awaiting recovery.',11)
page('05   /   Algorithms','How the detector reaches a decision')
sub('Three-way textual baseline [1]')
code("""for path in fixed_package_paths:
    if A == B or either side equals base: take the changed version
    else: run git merge-file -p A base B in temporary storage
    on tool failure: record unknown and stop
predict conflict if any file contains a reported conflict""")
para('The equality checks operate per file. A path changed by only one agent needs no line comparison. This explains how two compatible file decisions can combine into a broken dependency.')
sub('Structural analysis [2]')
code("""for each changed Python file on each side:
    parse base and edit, compare trees, index changes and references
suppress identical changes and compare shared file edits
for consumer, provider in [(A, B), (B, A)]:
    match changed references against the other side's definitions
    emit evidence for a possible rename (C09) or other matching rule
order findings by severity, rule, subject and identifier
return review for findings, clear for a complete scan without findings""")
para('The benchmark maps review to conflict and clear to compatible. Treat failed or incomplete scans as unknown. Python syntax trees expose definitions and calls. An alias or runtime lookup can still hide the effective target.')
sub('Candidate assessment')
para('Build a bounded prompt from the task and snapshots. Parse the returned files, check paths and compare the intended edit with the current workspace. Review each replacement before application. Assess static structure separately from runtime acceptance. No model response was executed in preparing this report.')
page('06   /   Method','A controlled pilot with frozen labels')
sub('Sampling and unit of analysis')
para('One case contains a common Python package, two tasks and two edited snapshots. Six templates each contribute ten cases. They cover shared expressions, deletion against modification, signature changes, renamed providers, multi-file class edits and independent changes. Inputs use fixed paths, integer behavior and no external services. This design limits variation outside the selected changes.')
sub('Label review')
para('The original labels and an independent AI pass were retained separately. A fresh GPT-6 Codex context saw opaque identifiers, the rule, tasks and source. It had no predictions, family labels, tests or reference answers in its packet. The reviewer supplied reasons and confidence. Both sets assigned 50 conflicts and 10 compatible pairs. No disagreement required adjudication.')
para('Observed agreement was 60/60. Expected agreement from the two class proportions was (50/60)^2 + (10/60)^2 = 0.7222. Cohen kappa was (1 - 0.7222)/(1 - 0.7222) = 1 [3]. The frozen record preceded detector scoring. Shared assumptions can still bias both label sets.')
sub('Paired comparisons')
para('Both detectors saw each case twice. Require agreement between repeats and count each classified ID once. Report unknowns separately. For resolution, select an overlapping expression and a dependency. Compare the same local Qwen2.5-Coder 3B model [4] with and without structural evidence at seeds 42 and 43, alternating order. Keep temperature 0.2, context 4,096 and output limit 768 with no retries.')
para('The M13 run collected responses for static review. M14 assessed the eight archived responses once in restricted containers. The acceptance checks included task probes designed after viewing the responses. See docs/M14_SECURITY.md for the controls and limitations.',11,10,gray)
page('07   /   Results','Ten extra detections share one cause')
sub('RQ1. How often did decisions match the labels?')
para('Both repeats agreed on every ID. Coverage was 60/60 for each method. A true positive is a conflict flagged for review. A false negative is a labeled conflict that the method cleared.')
rows(['Method|TP|TN|FP|FN|Precision|Recall|F1|Accuracy','Git|40|10|0|10|100%|80%|88.9%|83.3%','AST|50|10|0|0|100%|100%|100%|100%'],[70,39,39,39,39,74,62,60,76])
para('Precision divides true positives by all flags. Recall divides them by the 50 labeled conflicts. F1 is the harmonic mean of precision and recall. Accuracy includes the ten compatible cases.')
sub('RQ2. What escaped the text comparison?')
para('All ten differences came from a renamed provider and a new consumer. Git accepted each file separately. The structural detector linked the consumer to the changed provider and flagged rule C09. The other 50 decisions matched across both methods.')
code("""Case c0e03e14de96    dependency    Git compatible    AST review
Case 6d309fd33585    overlap       Git conflict      AST review
Case 125cd8e7eba3    independent   Git compatible    AST clear""")
para('This 16.7 percentage point difference describes the chosen mix. Removing the dependency family leaves 50/50 correct for each detector. A corpus with more independent projects could change the result in either direction.')
para('Evidence: research/metrics/decisions.csv and research/results/m13-detection.json.',10,10,gray)
page('08   /   Results','A valid program can lose a task')
sub('RQ3 and RQ4. Did structural context preserve both edits?')
rows(['Method|Compiled|AST match|Task A|Task B|All checks','Model alone|4/4|2/4|2/4|2/4|2/4','With AST|4/4|0/4|4/4|0/4|0/4'],[107,77,83,71,71,89])
para('The unaided model passed both dependency attempts and returned the original arithmetic behavior twice. Both assisted arithmetic responses kept the input shift but lost the doubling. Both assisted dependency responses kept the renamed provider but omitted audit.report. Each method produced two distinct packages across four attempts.')
para('All eight compiled. Of twelve overlapping checks per method, six passed without assistance and four with assistance. A complete attempt required the combined test and both task probes. These results provide no evidence of a repair advantage for the assisted prompt in this sample.')
sub('RQ5. What did the local runs cost?')
para('Median detection time was 49.21 ms for Git and 2.55 ms for AST across 120 trials each. Git timings include process startup when required. Generation medians were 692.5 ms unaided and 450.5 ms assisted. The first unaided request took 4.519 seconds. Warm-up and order complicate the comparison.')
para('A separate sampling replay observed 2,063.3 MiB peak model allocation during paired generation. Python memory excluded Git and Ollama. This is insufficient to predict total host memory or concurrent throughput.')
sub('RQ6. Which categories failed?')
para('Both methods lost doubling. Only the assisted responses lost the dependency consumer. The other four families had no repair trials. Changing seeds did not change the returned packages.')
page('09   /   Interpretation','What the evidence supports')
sub('Construct validity')
para('The text baseline asks whether Git reports overlapping text edits. The structural detector asks whether a reviewer should inspect a pair. A clean merge can be correct as a textual operation and still leave broken Python. Exact AST equality also excludes alternative valid designs. Behavior is measured only for selected inputs.')
sub('Internal validity')
para('The blind reviewer shared an AI context ecosystem with development. Its exact build and sampling controls were unavailable. The known reference-suite gap on case 68992b2d34ed concerns a different case. Keep the supplementary test versioned and separate from the original results. The two post hoc task probes need prospective replication.')
sub('External validity and uncertainty')
para('There are six related templates, ten compatible cases and only two selected resolution tasks. The archived nominal 95% Wilson intervals for detection accuracy are 72.0 to 90.7% and 94.0 to 100%. Their independence assumption is weak here. No population ranking or significance claim follows.')
sub('Next study')
para('Freeze a new protocol before generation. Sample projects from different domains and separate them by repository. Obtain two independent human judgments and adjudicate disagreements before running detectors. Include aliases, dynamic dispatch and compatible edits. Predefine held-out behavior tests, compare within task and estimate uncertainty by repository.')
sub('Conclusion')
para('A reviewer gains a concrete clue when a changed provider meets a new import. Keep the explanation visible and verify each requirement independently before accepting a repair. The pilot leaves open whether another prompt, model or test design would improve repair quality.',12,8,green,'Helvetica-Bold')
page('10   /   Sources','References and evidence index')
for title,url,scope in [
 ('[1] Git project. git-merge-file documentation.','https://git-scm.com/docs/git-merge-file','Three-way file argument order and conflict-count semantics.'),
 ('[2] Python Software Foundation. ast, Python 3.12.','https://docs.python.org/3.12/library/ast.html','Parser, abstract syntax trees and visitor interfaces.'),
 ('[3] Scikit-learn developers. cohen_kappa_score.','https://scikit-learn.org/stable/modules/generated/sklearn.metrics.cohen_kappa_score.html','Definition of chance-corrected agreement. The calculation uses local counts.'),
 ('[4] Hui, B. et al. Qwen2.5-Coder Technical Report (2024).','https://arxiv.org/abs/2409.12186','Model family and 3B variant. All scores in this report come from local runs.')]:
 para(title,12,1,ink,'Helvetica-Bold')
 c.linkURL(url,(48,H-y-3,540,H-y+10))
 para(url,10,1,green)
 para(scope,11,12,gray)
sub('Local records included in the distribution')
rows(['Source|What to verify','research/experiments/protocol.md|Eligibility, controls, order and seeds','research/ground_truth/|Blind packet, original, reviewer and freeze','research/metrics/decisions.csv|One prediction pair per scenario','research/metrics/outcomes.csv|Eight attempts and failure reasons','research/results/m14-evidence.zip|Raw results and checksums','docs/M14_SECURITY.md|One-time execution controls','docs/submission/Developer.md|Rebuild and integrity instructions'],[230,267])
para('External references were checked for the indicated claims on 16 December 2026. The technical report is a preprint. Project records document the implementation and pilot. No independent replication or publication approval is implied.',10,10,gray)
finish()
c.save()

W,H=960,540
c=Canvas(str(D/'Defense.pdf'),pagesize=(W,H),invariant=1)
c.setTitle('Conflict Lab | Project defense')
def slide(num,head,points,foot,chart=None):
 dark=num in [1,5,9]
 fg=white if dark else ink
 accent=teal if dark else green
 box(0,0,W,H,ink if dark else '#F7FAFC')
 label(54,53,'CONFLICT LAB     /     SOFTWARE ENGINEERING',14,accent,'Helvetica-Bold')
 label(856,53,'%02d / 09'%num,14,accent)
 pos=126
 for l in simpleSplit(head,'Helvetica-Bold',38,850):
  label(54,pos,l,38,fg,'Helvetica-Bold');pos+=46
 pos+=14
 if chart:
  for name,v,m in chart:
   label(54,pos+18,name,20,fg,'Helvetica-Bold')
   box(270,pos,486,20,'#36516B' if dark else '#DEE6EF')
   box(270,pos,486*v/m,20,accent)
   label(782,pos+18,f'{v} / {m}',21,fg,'Helvetica-Bold')
   pos+=47
  pos+=12
 for p in points:
  for line in simpleSplit(p,'Helvetica',23,836):
   label(54,pos,line,23,fg);pos+=31
  pos+=16
 assert pos<493,(num,pos)
 box(54,471,850,1,accent)
 label(54,504,foot,14,accent,'Helvetica-Bold')
 c.showPage()
slide(1,'Can a clean merge break a program?',[
 'Conflict Lab compares two independent Python edits against one shared starting point.',
 'The project tests whether syntax trees reveal conflicts and whether the same evidence helps a local model repair them.'],'Academic project defense     /     16 December 2026')
slide(2,'Two files can disagree about one name',[
 'Agent A renames a function in the provider module.',
 'Agent B adds a caller that imports the old name from that module.',
 'Git can accept both files. The caller now depends on a name the provider no longer exports.'],'Worked example     /     Reports     /     Broken import     /     c0e03e14de96')
slide(3,'Each agent gets a separate copy',[
 'Conflict Lab records the original commit and gives both agents the same starting code.',
 'A local model proposes edits. The reviewer checks the proposed files before applying each change to its own workspace.',
 'The detector compares both sets of edits and links references to changed definitions.'],'Implementation     /     FastAPI, SQLite, Git, Python AST and local Ollama')
slide(4,'The pilot compares 60 synthetic cases',[
 'Six templates supplied ten cases each. The original labels marked 50 conflicts and 10 compatible pairs.',
 'A blind AI reviewer agreed on all 60. Human verification remains pending.',
 'Each detector ran twice. Repeated decisions agreed, so each case counts once.'],'Evidence     /     research/ground_truth and research/experiments/protocol.md')
slide(5,'One rename pattern explains the gap',[
 'Each method cleared the ten compatible cases. The structural detector flagged ten more conflicts, all in the dependency family.'],'Correct decisions against frozen AI-reviewed labels     /     research/metrics/decisions.csv',[('Git text merge',50,60),('Python AST',60,60)])
slide(6,'The model lost part of the task',[
 'All eight responses compiled. Both assisted arithmetic edits lost the doubling step. Both assisted dependency edits omitted the caller.',
 'Two tasks and two seeds cannot establish a general ranking.'],'Attempts passing all checks     /     research/metrics/outcomes.csv',[('Model alone',2,4),('With AST evidence',0,4)])
slide(7,'Approval and validation serve different roles',[
 'Approval records which proposal a reviewer accepts. Static checks examine the candidate without running it.',
 'The behavioral results came from one restricted Docker evaluation of archived responses. The current dashboard cannot repeat that run.',
 'Merge Manager shows a preview. Live integration writes remain disabled.'],'Controls     /     docs/M14_SECURITY.md and WINDOWS.md')
slide(8,'Live demonstration',[
 'Open Reports and generate Broken import. Follow rule C09 from the caller to the renamed provider.',
 'Compare Overlapping changes with Independent changes. Show when the detectors agree.',
 'Open Research Analytics and filter to the dependency family. Inspect one unsuccessful repair.'],'Restricted demo     /     scripts/Demo_Windows.bat     /     127.0.0.1:8015')
slide(9,'The detector flagged a risk. The repair still lost a task.',[
 'Conflict Lab exposed a dependency risk that a text merge missed in these examples. Adding that evidence to the prompt did not improve repair success.',
 'The next study needs independent human labels, more repositories and tests written before generation.'],'Pilot conclusion     /     Full results and limitations in Report.pdf, pages 8 to 11')
c.save()
# Diagram appendix. Coordinates are in points measured from the top.
W,H=960,620
c=Canvas(str(D/'Diagrams.pdf'),pagesize=(W,H),invariant=1)
c.setTitle('Conflict Lab | Architecture diagrams')
def canvas(i,title,subtitle):
 if i>1:c.showPage()
 box(0,0,W,7,green)
 label(40,44,'CONFLICT LAB    /    DESIGN APPENDIX     %02d'%i,11,green,'Helvetica-Bold')
 label(40,88,title,28,ink,'Helvetica-Bold')
 label(40,116,subtitle,13,gray)
def line(x,y,a,b):
 c.setStrokeColor(HexColor(blue));c.setLineWidth(1.35);c.line(x,H-y,a,H-b)
def arrow(x,y,a,b):
 from math import atan2,sin,cos
 line(x,y,a,b)
 angle=atan2(b-y,a-x)
 for t in (-.47,.47):line(a,b,a-8*cos(angle+t),b-8*sin(angle+t))
def node(x,y,title,detail='',w=210):
 box(x-w/2,y-27,w,54,'#E2F1F0')
 label(x,y-3 if detail else y+5,title,13,ink,'Helvetica-Bold','center',w-5)
 if detail:label(x,y+16,detail,11,gray,'Helvetica','center',w-5)
def edge(x,y,a,b,t):
 arrow(x,y,a,b)
 label((x+a)/2,(y+b)/2-7,t,11,blue,'Helvetica','center',abs(a-x)-4)
canvas(1,'Use cases','The owner controls workspace writes. Research views use a separate frozen data source.')
for i,(actor,a,b) in enumerate([('Owner','Import a Python project','Verify the baseline'),('Agent operator','Request proposed edits','Approve reviewed files'),('Reviewer','Inspect conflicts','Validate a candidate'),('Researcher','Compare detector runs','Export pilot evidence')]):
 y=186+110*i
 node(136,y,actor,w=180)
 for dy,t in [(-25,a),(25,b)]:
  arrow(226,y,459,y+dy)
  c.setStrokeColor(HexColor(green));c.ellipse(460,H-y-dy-22,850,H-y-dy+22)
  label(655,y+dy+4,t,14,ink,'Helvetica','center')
canvas(2,'Data flow','The upper path changes an agent copy only after review. The lower path reads archived outcomes.')
for y,a,b,d,r,s in [(184,'Python project','Import and capture','Protected original','files','snapshot'),(298,'Agent copies','Local generation','Edit proposal','context','structured files'),(412,'Three snapshots','Structural detection','Conflict Center','source','evidence'),(526,'Frozen archives','Integrity and metrics','Research Analytics','pinned inputs','tables')]:
 for x,t in [(145,a),(480,b),(815,d)]:node(x,y,t)
 edge(250,y,375,y,r);edge(585,y,710,y,s)
for yy,txt in [(184,'copy into two workspaces'),(298,'review and apply, then read all versions')]:
 line(815,yy+27,815,yy+56);line(815,yy+56,145,yy+56);arrow(145,yy+56,145,yy+87)
 label(480,yy+50,txt,11,blue,'Helvetica','center')
def sequence(i,title,actors,steps):
 canvas(i,title,'Time runs down the page. Arrows show the order and direction of messages.')
 for x,a in zip([125,362,599,836],actors):
  node(x,168,a,w=172);line(x,195,x,575)
 for j,(a,b,t) in enumerate(steps):
  y=237+45*j
  x=125+a*237;dest=125+b*237
  arrow(x,y,dest,y)
  label((x+dest)/2,y-7,t,12,ink,'Helvetica','center',abs(dest-x)-6)
sequence(3,'Generation sequence',['Operator','Agent API','Worker','Ollama'],[(0,1,'Submit instruction'),(1,2,'Schedule stored task'),(1,0,'Return task identity'),(2,3,'Send bounded prompt under lock'),(3,2,'Return model response'),(2,1,'Expose stored result through API'),(0,1,'Fetch proposal'),(1,0,'Show files for review')])
sequence(4,'Application and review sequence',['Operator','API','Application service','Managed storage'],[(0,1,'Approve task edits'),(1,2,'Check task and workspace'),(2,3,'Verify files and stage recovery'),(2,3,'Write approved edits'),(3,2,'Confirm file state'),(2,1,'Return application status'),(0,1,'Request fresh conflict scan'),(1,0,'Show findings or scan issues')])
canvas(5,'Class relationships','The generation task is a function. It connects task scheduling to generation without subclassing either service.')
for y,a,b,d,e,t in [(195,'CodingAgent','identity, name, display_name','AgentIdentity','AGENT_A, AGENT_B','holds one'),(334,'AgentTaskWorker','submit(), shutdown()','ThreadPoolExecutor','submit(), shutdown()','delegates work to'),(473,'AgentGenerationService','generate_edits()','OllamaClient','list_models(), generate()','uses client')]:
 node(204,y,a,b,284);node(756,y,d,e,284);edge(346,y,614,y,t)
label(62,565,'AgentTaskWorker schedules run_generation_task, which calls AgentGenerationService after collecting context.',13,gray)
canvas(6,'SQLite relationships','Arrows run from parent to child. Labels give the number of children per parent. PK and FK denote primary and foreign keys.')
for x,y,t,d in [(139,181,'projects','PK id'),(475,181,'repositories','PK id, FK project_id'),(818,181,'baselines','PK id, FK repository_id'),(139,306,'experiments','PK id, FK project_id'),(139,431,'activity_logs','PK id, optional FK project_id'),(475,306,'agent_workspaces','PK id, FK repository_id'),(818,306,'agent_commits','FK workspace_id, repository_id'),(475,431,'agent_tasks','PK id, FK workspace_id'),(475,556,'agent_generation_results','PK and FK task_id'),(818,556,'agent_edit_applications','PK and FK task_id')]:
 node(x,y,t,d,218)
for x,y,a,t in [(248,181,366,'0..1'),(584,181,709,'0..1'),(584,306,709,'0..*'),(584,556,709,'0..1')]:edge(x,y,a,y,t)
for x,y,t in [(139,181,'0..*'),(475,181,'0..2'),(475,306,'0..*'),(475,431,'0..1')]:
 arrow(x,y+27,x,y+98);label(x+9,y+65,t,11,blue)
line(42,208,42,243);line(42,243,15,243);line(15,243,15,431);arrow(15,431,30,431);label(20,374,'0..*',11,blue)
line(550,208,550,242);line(550,242,818,242);arrow(818,242,818,279);label(675,235,'0..*',11,blue)
c.save()
