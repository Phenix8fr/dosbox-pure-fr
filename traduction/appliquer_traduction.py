# -*- coding: utf-8 -*-
# Applique la traduction française (traduction_fr.txt) aux sources de DOSBox Pure Unleashed,
# puis la petite correction qui permet d'afficher les accents dans le menu (police du BIOS, page de code 437).
# Utilisation : python appliquer_traduction.py <dossier racine contenant dosbox-pure et dosbox-pure-unleashed>
# Le script peut être relancé sans risque : un texte déjà traduit n'est plus reconnu.
import re, sys, os, io

racine = sys.argv[1] if len(sys.argv) > 1 else '.'
ici = os.path.dirname(os.path.abspath(__file__))
table = os.path.join(ici, 'traduction_fr.txt')

# --- 1. lecture de la table ---
sections = {}
courant = None
for ligne in io.open(table, encoding='utf-8'):
    ligne = ligne.rstrip('\r\n')
    if ligne.startswith('### '): courant = ligne[4:].strip(); sections[courant] = []; continue
    if not ligne or ligne.startswith('#') or ' ||| ' not in ligne: continue
    en, fr = ligne.split(' ||| ', 1)
    sections[courant].append((en, fr))

# --- 2. remplacement des textes ---
manquants = []
total = 0
for fichier, paires in sections.items():
    chemin = os.path.join(racine, fichier)
    s = io.open(chemin, encoding='utf-8', newline='').read()
    options = fichier.endswith('core_options.h')
    for en, fr in paires:
        motif = re.compile('"' + re.escape(en) + '"')
        n = 0
        def remplace(m):
            global total
            nonlocal_n[0] += 1
            return '"' + fr + '"'
        nonlocal_n = [0]
        morceaux = []
        pos = 0
        for m in motif.finditer(s):
            avant = s[max(0, m.start() - 40):m.start()]
            apres = s[m.end():m.end() + 20]
            if options:
                # jamais la valeur enregistrée { "valeur", "libellé" } ni la valeur par défaut
                if re.search(r'\{\s*$', avant) and re.match(r'\s*,\s*"', apres): continue
                if re.match(r'\s*\r?\n\s*\}', apres): continue
            if re.search(r'#\s*include\s*$', avant): continue
            morceaux.append(s[pos:m.start()]); morceaux.append('"' + fr + '"'); pos = m.end(); n += 1
        morceaux.append(s[pos:])
        s = ''.join(morceaux)
        total += n
        if n == 0: manquants.append((fichier, en))
    io.open(chemin, 'w', encoding='utf-8', newline='').write(s)

# --- 3. accents dans le menu (dosbox_pure_osd.h) ---
osd = os.path.join(racine, 'dosbox-pure/dosbox_pure_osd.h')
s = io.open(osd, encoding='utf-8', newline='').read()
crlf = '\r\n' in s                      # fichiers en fin de ligne Windows (git sous Windows)
if crlf: s = s.replace('\r\n', '\n')
corrections = [
('struct DBP_BufferDrawing : DBP_Buffer\n',
 '''// [FR] Les textes sont en UTF-8 : conversion vers la police du BIOS (page de code 437) pour afficher les accents
static unsigned char DBP_UTF8ToCP437(const char*& p)
{
	unsigned char c = (unsigned char)*(p++);
	if (c < 0x80) return c;
	if (c < 0xC0) return 15;
	int extra = (c >= 0xF0 ? 3 : (c >= 0xE0 ? 2 : 1));
	Bit32u u = c & (0x3F >> extra);
	for (; extra && ((unsigned char)*p & 0xC0) == 0x80; extra--) u = (u << 6) | ((unsigned char)*(p++) & 0x3F);
	switch (u)
	{
		case 0xE9: return 0x82; case 0xE8: return 0x8A; case 0xEA: return 0x88; case 0xEB: return 0x89;
		case 0xE0: return 0x85; case 0xE2: return 0x83; case 0xE4: return 0x84; case 0xE7: return 0x87;
		case 0xEE: return 0x8C; case 0xEF: return 0x8B; case 0xF4: return 0x93; case 0xF6: return 0x94;
		case 0xF9: return 0x97; case 0xFB: return 0x96; case 0xFC: return 0x81; case 0xFF: return 0x98;
		case 0xC9: return 0x90; case 0xC7: return 0x80; case 0xC4: return 0x8E; case 0xD6: return 0x99; case 0xDC: return 0x9A;
		case 0xC0: case 0xC2: return 'A'; case 0xC8: case 0xCA: case 0xCB: return 'E'; case 0xCE: case 0xCF: return 'I';
		case 0xD4: return 'O'; case 0xD9: case 0xDB: return 'U';
		case 0xAB: return 0xAE; case 0xBB: return 0xAF; case 0xB0: return 0xF8; case 0x153: return 'o'; case 0x2019: return '\\'';
		case 0xA0: case 0x202F: return ' ';
	}
	return 15;
}
static int DBP_Utf8Len(const char* s) { int n = 0; for (; *s; s++) if (((unsigned char)*s & 0xC0) != 0x80) n++; return n; }

struct DBP_BufferDrawing : DBP_Buffer
'''),
('PrintOutlined(lh, x + (int)((w-strlen(msg)*CW)/2), y, msg, col, colol);',
 'PrintOutlined(lh, x + (int)((w-DBP_Utf8Len(msg)*CW)/2), y, msg, col, colol);'),
('''		for (const char* p = msg, *pEnd = p + (maxw / CW); *p && p != pEnd; x += CW)
		{
			unsigned char c = *(p++);
			if (c >= 128) { c = (unsigned char)15; } // substitute and show each UTF8 byte''',
 '''		for (const char* p = msg; *p && maxw >= CW; x += CW, maxw -= CW)
		{
			unsigned char c = DBP_UTF8ToCP437(p); // [FR] accents affichés avec la police du BIOS'''),
('''			for (lastspace = NULL, p = line, pmax = p + lineLength; *p && p != pmax;) { if (*(++p) <= ' ' && *(lastspace = p) == '\\n') break; }''',
 '''			int nchars = 0; // [FR] compte les caractères (UTF-8) et non les octets
			for (lastspace = NULL, p = line; *p && nchars != lineLength;) { ++p; if (((unsigned char)*p & 0xC0) != 0x80) nchars++; if ((unsigned char)*p <= ' ' && *(lastspace = p) == '\\n') break; }'''),
('strlen = (int)item.str.length();', 'strlen = DBP_Utf8Len(item.str.c_str());'),
('int lbllen = (int)strlen(lbl);', 'int lbllen = DBP_Utf8Len(lbl);'),
]
probleme = []
for ancien, nouveau in corrections:
    if nouveau.split('\n')[0] in s and ancien not in s: continue          # déjà appliqué
    if s.count(ancien) != 1: probleme.append(ancien.strip().split('\n')[0][:70]); continue
    s = s.replace(ancien, nouveau)
if crlf: s = s.replace('\n', '\r\n')
io.open(osd, 'w', encoding='utf-8', newline='').write(s)

print('Textes remplacés : %d' % total)
if manquants:
    print('Textes de la table introuvables (déjà traduits, ou modifiés dans une nouvelle version) : %d' % len(manquants))
    for f, en in manquants: print('   [%s] %s' % (os.path.basename(f), en))
if probleme:
    print('ATTENTION : correction des accents non appliquée (code modifié dans une nouvelle version) :')
    for p in probleme: print('   ' + p)
    sys.exit(1)
print('Correction des accents : OK')
