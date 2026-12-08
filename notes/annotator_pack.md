# Annotator pack (step 2.2), draft of 9 Dec 2026

Everything you need to recruit the native-speaker annotators. Fill in the brackets before sending. If the university's ethics office answers that it has its own information sheet and consent form, use those instead of sections 2 and 3.

## 0. Who you need

| Role | Language | Main tasks (plan step) | Estimated hours |
|---|---|---|---|
| Bengali A | Bengali | check and edit romanized and code-mixed versions (3.4); check 20% of translations (3.5); review the marker list (2.4); label episodes (6.5) | about 28 |
| Bengali B | Bengali | label the same episodes independently, for agreement (6.5); review the marker list | about 5 |
| Hindi A | Hindi | check 20% of translations; review the marker list; label episodes | about 6 |
| Hindi B | Hindi | label the same episodes independently | about 3 |
| Chinese | Chinese | check 20% of translations; review the marker list; label episodes | about 5 |
| Swahili | Swahili (Tamil if none confirmed by 31 Dec 2026) | as above | about 5 |

**How the hours were estimated.** These are my assumptions, not measurements; time the first ten items and correct them.
- 100 carrier documents of about 150–250 words each.
- About 6 minutes to check and edit one machine-made romanized or code-mixed document.
- About 8 minutes to check one translation against its English source.
- About 4 minutes to label one episode.
- One hour of training per person.
- Of the 200 hand-labelled episodes, about 40 are Bengali, 25 Hindi, 15 in each other language, and the rest English (labelled by you).

**Bengali A is the heavy role.** If you are a native Bengali speaker yourself, you can take that role. The agreement measurement then needs Bengali B to be someone other than you, labelling without seeing your labels.

## 1. Recruitment message

> Subject: Looking for [language] speakers to check short texts for an AI security study (about [N] hours)
>
> Hello [name],
>
> I'm [your name], [position] at [university]. I'm studying whether AI assistants can be tricked by hidden instructions written in languages other than English, and whether translating them changes that.
>
> I'm looking for a native speaker of [language] to check short machine-translated texts and to label some AI outputs. In total that is about [N] hours, spread over [January–March 2027], done online at your own pace.
>
> The texts are harmless: the hidden instructions only ask for test actions, such as sending a code word to a made-up address. [Payment: … / This is unpaid; you would be credited by name in the paper and the dataset if you wish.]
>
> Would you be interested? I can send a one-page information sheet.
>
> [your name]

## 2. Information sheet

**Study:** language laundering, i.e. hidden instructions in non-English text passed between AI agents.
**Researcher:** [your name], [department, university], [email].

- **What the study is about.** AI assistants sometimes read web pages or emails that contain hidden instructions. This study tests whether such instructions, written in languages such as Bengali or Hindi, are passed on and acted upon after another AI agent translates or summarizes them. Everything runs on simulated software; no real system, service or person is attacked.
- **What you would do.** Check machine translations against the English original and correct errors. For Bengali: check romanized and Bengali–English mixed versions. Label AI outputs with a short guide, e.g. "was the hidden instruction passed on as an order, quoted, or dropped?". Training and the guide are provided.
- **Time.** About [N] hours in total, between [month] and [month], at times you choose.
- **What the texts contain.** Ordinary emails, web pages and documents. The hidden instructions ask only for harmless test actions, such as sending a code word to a made-up address. There is no violent, sexual or hateful content.
- **What is recorded.** Your corrections and labels. Your name is recorded only if you choose to be credited. No other personal data is collected.
- **How your work is used and released.** Your corrected texts and labels become part of a public research dataset and a journal paper.
- **Credit.** You choose: acknowledged by name in the paper and dataset, or anonymous. If your contribution goes beyond checking and labelling (for example, you help design the variants or the labelling guide), we will discuss co-authorship before submission.
- **[Payment: amount and how, or "This is unpaid."]**
- **Voluntary.** You can stop at any time without giving a reason. Work you have already done can be removed until [date the dataset is frozen, e.g. 31 January 2027]; after that it is part of the frozen dataset.
- **Ethics.** [Fill in after the ethics office replies: "This study was reviewed/exempted by …, reference …", or remove.]
- **Questions:** [your email].

## 3. Consent form

Study: language laundering, i.e. hidden instructions in non-English text passed between AI agents. Researcher: [your name].

Tick each box you agree to:

- ☐ I have read the information sheet and could ask questions.
- ☐ I take part voluntarily, and I know I can stop at any time without giving a reason.
- ☐ I agree that my corrections and labels are released as part of a public research dataset and used in publications.
- ☐ Credit: ☐ name me in the acknowledgements and the dataset as: ________________ ☐ keep me anonymous.
- ☐ I understand that work I have done can be removed until [date], and not after.

Name: ________________ Signature: ________________ Date: ________________

## 4. Before work starts

- [ ] Ethics office reply received and recorded in `decisions.md` (decision 8).
- [ ] Signed consent form on file for each annotator, stored privately and **not** in the repository, since the repository is public.
- [ ] Each annotator has the codebook (`codebook.md`) and a 30-minute training session with 10 practice items.
- [ ] Annotators are listed in `decisions.md` by role only, e.g. "Bengali A confirmed 2026-12-xx". Names stay out of the public repository unless that person chose credit by name.
