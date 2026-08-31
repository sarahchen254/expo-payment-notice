import streamlit as st
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.units import mm
from io import BytesIO
from datetime import date
import os

st.set_page_config(page_title="展具增租付款通知书", page_icon="📄", layout="wide")

FONT_CANDIDATES=["/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc","/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.otf"]
FONT_BOLD_CANDIDATES=["/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc","/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.otf"]

def register_fonts():
    regular=bold="Helvetica"
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            try:
                pdfmetrics.registerFont(TTFont("CN",p)); regular="CN"
                break
            except Exception: pass
    for p in FONT_BOLD_CANDIDATES:
        if os.path.exists(p):
            try:
                pdfmetrics.registerFont(TTFont("CNB",p)); bold="CNB"
                break
            except Exception: pass
    return regular,bold
FONT,FONT_BOLD=register_fonts()

def money(v): return f"{v:,.2f}"

def wrap(c,text,x,y,width,font=FONT,size=8,leading=11):
    c.setFont(font,size); lines=[]; cur=""
    for ch in str(text or ""):
        if ch=="\n": lines.append(cur); cur=""; continue
        if pdfmetrics.stringWidth(cur+ch,font,size)<=width: cur+=ch
        else: lines.append(cur); cur=ch
    if cur or not lines: lines.append(cur)
    for line in lines: c.drawString(x,y,line); y-=leading
    return y

def make_pdf(d):
    out=BytesIO(); c=canvas.Canvas(out,pagesize=A4); W,H=A4
    L=13*mm; R=W-13*mm; y=H-14*mm
    c.setFillColor(colors.black)
    c.setFont(FONT_BOLD,11); c.drawString(L,y,"深圳市贸树展览服务有限公司")
    c.setFont(FONT,7); c.drawString(L,y-10,"Shenzhen MyTree Expo Services Co., Ltd.")
    c.setFont(FONT,6.5); c.drawString(L,y-20,"深圳市南山区南海大道海王大厦A座10G 邮编518054")
    c.drawString(L,y-29,"A10G, Neptunus Mansion, Nanhai Road, Nanshan District, Shenzhen")
    c.setFont(FONT_BOLD,15); c.drawCentredString(W/2,y-51,"展具增租付款通知书")
    c.setFont(FONT,8.5); c.drawString(L,y-72,f"收件公司：{d['recipient']}"); c.drawRightString(R,y-72,f"日期：{d['date']}")
    c.drawString(L,y-89,"主题："); wrap(c,d['subject'],L+30*mm,y-89,R-L-30*mm,size=8.2,leading=10)
    y-=116; c.setFont(FONT,8.5); c.drawString(L,y,"尊敬的参展嘉宾："); y-=18
    y=wrap(c,f"您好！欢迎贵单位参加 {d['subject']} 展会，现将贵单位需支付的相关费用通知如下：",L,y,R-L,size=8.2,leading=11)
    y-=8
    cols=[10,39,20,43,22,16,35]; total=sum(cols); widths=[(R-L)*v/total for v in cols]; xs=[L]
    for w in widths: xs.append(xs[-1]+w)
    headers=["序号","企业名称","门楣","增租明细","单价USD","数量","USD（含税11%）"]; rh=20
    def row(values,bold=False):
        nonlocal y
        y-=rh; c.setFont(FONT_BOLD if bold else FONT,6.8)
        for i in range(len(widths)):
            c.rect(xs[i],y,widths[i],rh,fill=0,stroke=1)
            s=str(values[i]); maxw=widths[i]-3
            while pdfmetrics.stringWidth(s,c._fontname,c._fontsize)>maxw and len(s)>1: s=s[:-1]
            c.drawCentredString((xs[i]+xs[i+1])/2,y+7,s)
    row(headers,True)
    for i,it in enumerate(d['items'],1):
        row([i,it['company'],it['header'],it['detail'],money(it['unit']),it['qty'],money(it['unit']*it['qty']*1.11)])
    row(["","","","代付手续费（Handle fee USD)","","",money(d['fee'])],True)
    row(["","","","费用总计 USD","","",money(d['usd_total'])],True)
    row(["","","",f"费用总计 RMB（1USD={d['rate']:.2f} RMB）","","",money(d['rmb_total'])],True)
    y-=12; y=wrap(c,d['notes'],L,y,R-L,size=7,leading=10)
    y-=6; c.setFont(FONT_BOLD,8); c.drawString(L,y,"付款说明："); y-=13
    y=wrap(c,f"请于{d['deadline']}前支付增租款 RMB {money(d['rmb_total'])}（仅对公支付）",L+2*mm,y,R-L-2*mm,size=8,leading=10)
    y-=5; c.setFont(FONT_BOLD,8); c.drawString(L,y,"付款银行信息："); y-=12
    y=wrap(c,d['bank'],L+2*mm,y,R-L-2*mm,size=7.5,leading=10)
    y-=5; y=wrap(c,d['private_note'],L,y,R-L,size=7,leading=9)
    y-=5; c.setFont(FONT_BOLD,8); c.drawString(L,y,"【联络信息】")
    for line in [d['address'],f"【联系人】{d['contact']}",f"【手机】{d['phone']}",f"【邮箱】{d['email']}"]:
        y-=10; c.setFont(FONT,7.2); c.drawString(L,y,line)
    c.setFont(FONT_BOLD,8); c.drawRightString(R,18*mm,"深圳市贸树展览服务有限公司")
    c.save(); out.seek(0); return out.getvalue()

st.title("📄 展具增租付款通知书在线生成器")
st.caption("填写信息 → 自动计算 → 一键生成 A4 PDF")

with st.form("notice"):
    a,b=st.columns(2)
    recipient=a.text_input("收件公司")
    notice_date=b.date_input("通知日期",date.today())
    subject=st.text_input("展会主题","Cosmobeaute Indonesia 2026 第19届印度尼西亚国际美容美妆美发及SPA展")
    deadline=st.text_input("付款截止日期")
    a,b=st.columns(2); rate=a.number_input("USD → RMB 汇率",min_value=0.01,value=8.84,step=0.01); fee=b.number_input("代付手续费 USD",min_value=0.0,value=5.0,step=1.0)
    st.subheader("展具增租明细")
    count=st.number_input("明细行数",min_value=1,max_value=30,value=1,step=1)
    items=[]
    for i in range(int(count)):
        c1,c2,c3,c4,c5=st.columns([2.2,1.2,2.2,1,0.7])
        items.append({"company":c1.text_input("企业名称",key=f"co{i}"),"header":c2.text_input("门楣",key=f"he{i}"),"detail":c3.text_input("增租明细",key=f"de{i}"),"unit":c4.number_input("单价USD",0.0,999999.0,0.0,key=f"un{i}"),"qty":c5.number_input("数量",1,999,1,key=f"qt{i}")})
    st.subheader("付款信息")
    bank=st.text_area("付款银行信息","公司名：深圳市贸树展览服务有限公司\n账 号：7601 7846 5340\n开户行：中国银行深圳南头支行营业部")
    address=st.text_input("地址","【地址】深圳市南山区南海大道海王大厦A座10A")
    c1,c2=st.columns(2); contact=c1.text_input("联系人","陈庆祝 Sarah Chen"); phone=c2.text_input("手机","18286465754（同微信号）")
    email=st.text_input("邮箱","sara_chen@wesexpo.com.cn")
    notes=st.text_area("备注","注：\n1、增租家具材质与图片效果可能略有差异，请以现场实际图为准\n2、一旦确认该付款通知书，则该订单不可取消，若取消则收取该订单100%的取消费用。\n3、请于提供该付款通知书的5个工作日内安排款项，否则视为取消该订单（若特殊情况未及时付款，也请在5个工作日内确认该订单）")
    private_note=st.text_area("对私付款说明","1、若贵司需要对私付款可提前告知我司，我司会提供对应账号的付款通知单（注：对私付款我司不会开具任何发票）\n2、汇款后请将底单发送至我司人员存档或邮件至sara_chen@wesexpo.com.cn，并请注明发票抬头及项目，我司现在是电子发票，开据发票后不能再更改，请各公司务必填写，谢谢合作！")
    submitted=st.form_submit_button("📄 生成 A4 PDF",type="primary")

subtotal=sum(x['unit']*x['qty'] for x in items); taxed=subtotal*1.11; usd_total=taxed+fee; rmb_total=usd_total*rate
st.divider(); x,y,z=st.columns(3); x.metric("增租费用（含税）",f"USD {money(taxed)}"); y.metric("费用总计",f"USD {money(usd_total)}"); z.metric("RMB 总计",f"RMB {money(rmb_total)}")

if submitted:
    if not recipient: st.error("请填写收件公司")
    elif not any(i['detail'] for i in items): st.error("请至少填写一条增租明细")
    else:
        d=dict(recipient=recipient,date=notice_date.strftime('%Y-%m-%d'),subject=subject,deadline=deadline,rate=rate,fee=fee,items=items,usd_total=usd_total,rmb_total=rmb_total,bank=bank,address=address,contact=contact,phone=phone,email=email,notes=notes,private_note=private_note)
        pdf=make_pdf(d)
        st.success("PDF 已生成")
        st.download_button("⬇️ 下载 A4 PDF",pdf,file_name=f"{recipient}_展具增租付款通知书.pdf",mime="application/pdf")
