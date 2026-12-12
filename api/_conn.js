/*
 * Quartets: the daily "find the four groups of four" puzzle for your year.
 * Private helper (underscore = not a route); served by api/daily.js under ?conn=1,
 * so it doesn't need a Vercel function of its own.
 *
 * Sixteen people from your year, four hidden groups of four. A group can be a
 * plain name theme (surnames that are everyday words), a subject, a class or
 * a teacher, or wordplay (a name hidden in a name, an anagram, initials that
 * spell a chemical symbol). The four are a random mix each day, so there's no
 * pattern to learn, but every day's total difficulty sits in the same band
 * (see pickFour); they're shown as levels 1 to 4, easiest first.
 * Fixed answers, like a crossword: each of the sixteen fits only their own
 * group's category among the four, and no other name theme takes in four of
 * them. Shared subjects across groups are fine (and make good red herrings).
 *
 * One puzzle per (date, year), made on first request and stored; everyone in
 * the year gets the same one. Only display names are stored, never emails,
 * birthdays or scores. Subjects, classes and teachers are what Daily Guess Who
 * already tells a year about its own people.
 *
 * Tables (SETUP.md has the SQL):
 *   conn_puzzle(date, year, groups jsonb, created_at)          pk (date, year)
 *   conn_result(email, date, year, found jsonb, mistakes, solved, done, updated_at)  pk (email, date)
 */

/* The generator's version. Puzzles made by an older one are deleted and made
   again (see _connroute.js); bump this whenever the categories or rules change. */
export const QUARTETS_VERSION = 9;
/* From TRIPLETS_FROM the daily puzzle is Triplets: nine people, three groups of three, made by
   version 9. Days before keep the four-by-four puzzles they were made with (version 8 and older). */
export const TRIPLETS_FROM = "2026-11-21";

/* ── small word lists (lower case) ─────────────────────────────────── */
const L = s => s.split(' ');
const FLOWERS = new Set(L('lily rose ivy violet daisy poppy iris jasmine willow hazel holly heather fern rosie primrose marigold lavender magnolia azalea camellia dahlia flora flower blossom lotus olive laurel saffron sage juniper rowan aspen briar clover posy myrtle petal acacia cassia linnea zinnia tansy bryony ash oak cedar birch alder'));
const GEMS = new Set(L('ruby jade pearl amber jasper opal crystal garnet beryl coral jet onyx sapphire emerald diamond topaz agate esme jewel gemma'));
const MONTHS = new Set(L('january february march april may june july august september october november december'));
const JOBS = new Set(L('baker cooper smith carter turner taylor tailor butcher fisher fletcher mason miller porter potter thatcher weaver hunter shepherd sheppard archer chandler clark clarke cook draper farmer fowler gardener glover knight marshall page parker sawyer skinner slater spencer stewart steward tanner thatcher walker ward webb webster wright bishop chapman collier dyer falconer forester gardner harper judge keeper painter piper plumber ranger sailor shoemaker singer squire tucker barber bowman brewer butler carpenter deacon fowler gunner hooper lister mercer proctor sargent scrivener tyler waller'));
const COLOURS = new Set(L('black white green brown grey gray gold silver red blue pink scarlett scarlet violet amber rose ruby olive hazel ivory jet sable coral indigo lilac lavender azure tan teal crimson cherry plum'));
const ANIMALS = new Set(L('fox wolf bear lamb bull hart buck hogg hogg lyon lion seal fish salmon pike bass herring trout crabb crab mole hare rabbit badger otter deer stagg stag colt mare steed horse oxley moose roe buck nightingale drake swan crane hawk eagle falcon finch sparrow wren robin heron jay crow raven rook dove bird swift martin peacock gosling partridge parrott parrot mallard teal starling bunting lark'));
const BIRDS = new Set(L('swan crane hawk eagle falcon finch sparrow wren robin heron jay crow raven rook dove bird swift martin peacock gosling partridge parrott parrot mallard teal starling bunting lark nightingale drake'));
const PLACES = new Set(L('london paris york sydney perth darwin hobart brisbane adelaide melbourne canberra kent devon cornwall essex surrey chester lincoln preston bristol bath derby england ireland scott wales holland france china india jordan georgia sierra cuba chad israel kenya peru austin dallas houston denver phoenix boston orlando florence sienna verona victoria sofia vienna lima dakota savannah brooklyn camden carolina virginia paris hamilton wellington washington lancaster hudson aden'));
/* everyday words that are also surnames (Smart, Field, Ball) or first names (Grace, Sunny) */
const WORDY = new Set(L('smart full field fields ball buck lamb host cannon sparks spark ward park song rich hung burns young long short small stone wood woods hill hills green white brown black gray grey king bird fox hall bell lane day love hope price hunt best wise read page rice cash gold silver bush banks booth bond rock rocks brook brooks bridge bridges castle chamber church cross dean dove drake east west north south ford fort frost gale glass good grant hart heath holland house hope hunter jewel joy knight lake law lord mark marsh may meadow mill mills moon morning new noble oak park pearl pierce pike pool pope power rain rains ray reed ridge rivers rose rush salt sharp short sparrow spring steel sterling stone storm street summer summers swift thorn tower vine waters wells west wild winter wolf wood worth wren sands stamp sage cook coy bright bush chance cole crane dale dash dew fair free friend gay gentle gill glad hale hardy hay heart hood hook horn jolly kind lamb lock love lucky major marsh mason mayor meek merry mild moss nice page pardon parsons peck penny plum prince pride proud read reed rich rose sale sea shore silk sly snow spear star sweet tall tidy toy trim true vale wade warren wing wise yeo'));
const WORD_FIRST = new Set(L('grace sunny tiger ruby bill will rose hope joy faith sky river storm summer autumn honey jack mark pat rob sue star dawn eve ivy lily daisy holly hazel amber jade pearl april may june august art bob chance chase clay cole crystal dale dean drew faith frank gene gil glen grant guy harmony hunter iris jay jewel king lane lark lee mason max melody miles neil nick noble page penny pierce piper ray reed rich river robin rock rocky rusty sage scout skye sterling sterling summer tucker victor wade will willow win wren'));
/* names hidden inside longer first names: Hannah has Anna, William has Liam, Isabella has Bella
   (four letters or more, with at least two letters left over, so it's a find, not a nickname) */
const NICK = L('anna bella ella elle chris liam alex theo tina nina rita lena mina leah leon noel dean anne andy rick nick mark ivan eric rose lily ruby emma emily sara sarah dana dina gina jane joan june kate mary maya nora rosa rosie tess tom thom matt dave dan beth anna ella gabe jack jake joel john josh luke mike paul pete ross ryan sean will zach adam alan amos axel bert carl cole drew eden evan finn gail hope iris jade jean jess judy kyle lara lars leo levi lisa lois lola luca lucy luna mae mara max mila milo neil nell nico noah ollie omar otto owen remy rene rory ruth ryan saul seth stan tara tess toby tony vera wade yael zane zara zoe kian liv nate sian amie');
/* everyday words some first names are anagrams of: Liam is mail, Mary is army */
const WORDS = L('aim air and arm army art ate bury bale bean bear beat bird blue boat bone care cart cast cat clam coal cola dale dare date deal dean dear den dial dine dirt done door dote earl earn east ease edit end evil fare fear fire flea fold gale game gear glee hale heal hear heat hint hire horn idle inch item jar keen kale lace lair lake lame lane last late lead lean leap liar lied lies lime line lion lips list live loan lone lore lose lost lure mail male mane mare mate meal mean meat mile mine mint mire mist mite moat mode more name near neat nest nice nile nose note oath oils omen once oral ores pale pane pear pine plea poem pose race rail rain rang rate read real rein rest rice ride rile rind rise road roam robe role rose rude rule safe sail sale same sane save scar seal sear seat sent shoe silo sine sire site slab slay slot snag sole some sore spar spin star stem stop tale tame tea teak team tear tide tile time tins tire toes tone tore tram tray tree trim urn vale veil vile vine wane ware wear wine wire wore yarn year ales alert angel angle arise baker bread cider cried crate eager early earth hated heart hoser ideal inert lemon liner liver loser male malt manor meant miser moral needs noted onset opera other petal plate pleas ranged reins resin rinse risen serene siren slate snare stale steal tales tears teams tenor toner trace vowel wider');
const ANIMALS_HIDDEN = L('cat rat ant bee owl emu ape hen eel cod ram pig dog bat elk yak gnu cow doe ewe fox kid koi asp boar crow dove duck frog goat hare lamb lion mole moth mule newt seal slug swan toad wasp wolf worm bear deer mink orca puma');
/* only the symbols people remember from school */
/* first names shared with someone famous: the "how" is who */
const POP = { taylor:'Taylor Swift', billie:'Billie Eilish', ariana:'Ariana Grande', sia:'Sia', ed:'Ed Sheeran', harry:'Harry Styles',
  olivia:'Olivia Rodrigo', selena:'Selena Gomez', justin:'Justin Bieber', shawn:'Shawn Mendes', bruno:'Bruno Mars', troye:'Troye Sivan',
  dua:'Dua Lipa', kylie:'Kylie Minogue', adele:'Adele', rihanna:'Rihanna', miley:'Miley Cyrus', katy:'Katy Perry', charli:'Charli XCX',
  doja:'Doja Cat', lewis:'Lewis Capaldi', niall:'Niall Horan', zayn:'Zayn Malik', louis:'Louis Tomlinson', sabrina:'Sabrina Carpenter',
  conan:'Conan Gray', benson:'Benson Boone', gracie:'Gracie Abrams', tate:'Tate McRae', beyonce:'Beyoncé', demi:'Demi Lovato',
  camila:'Camila Cabello', halsey:'Halsey', lorde:'Lorde', khalid:'Khalid', drake:'Drake', britney:'Britney Spears', avril:'Avril Lavigne',
  delta:'Delta Goodrem', hayley:'Hayley Williams', nicki:'Nicki Minaj', cardi:'Cardi B', kendrick:'Kendrick Lamar', calvin:'Calvin Harris',
  zara:'Zara Larsson', rita:'Rita Ora', chappell:'Chappell Roan', elton:'Elton John', freddie:'Freddie Mercury', whitney:'Whitney Houston',
  shakira:'Shakira', lizzo:'Lizzo', tones:'Tones and I', guy:'Guy Sebastian', jessica:'Jessica Mauboy', keith:'Keith Urban' };
/* Australian prime ministers people would know, by first name or surname */
const PM_FIRST = { edmund:'Edmund Barton', alfred:'Alfred Deakin', chris:'Chris Watson', christopher:'Chris Watson', christian:'Chris Watson',
  george:'George Reid', andrew:'Andrew Fisher', joseph:'Joseph Lyons', joe:'Joseph Lyons', billy:'Billy Hughes', billie:'Billy Hughes', bill:'Billy Hughes',
  william:'William McMahon', stanley:'Stanley Bruce', stan:'Stanley Bruce', james:'James Scullin', earle:'Earle Page', earl:'Earle Page',
  robert:'Robert Menzies', rob:'Robert Menzies', bob:'Bob Hawke', arthur:'Arthur Fadden', john:'John Howard', frank:'Frank Forde',
  ben:'Ben Chifley', benjamin:'Ben Chifley', harold:'Harold Holt', gough:'Gough Whitlam', malcolm:'Malcolm Turnbull', paul:'Paul Keating',
  kevin:'Kevin Rudd', julia:'Julia Gillard', tony:'Tony Abbott', anthony:'Anthony Albanese', scott:'Scott Morrison' };
const PM_LAST = { rudd:'Kevin Rudd', gillard:'Julia Gillard', abbott:'Tony Abbott', turnbull:'Malcolm Turnbull', morrison:'Scott Morrison',
  albanese:'Anthony Albanese', howard:'John Howard', keating:'Paul Keating', hawke:'Bob Hawke', fraser:'Malcolm Fraser', whitlam:'Gough Whitlam',
  holt:'Harold Holt', menzies:'Robert Menzies', mcmahon:'William McMahon', gorton:'John Gorton', chifley:'Ben Chifley', curtin:'John Curtin',
  lyons:'Joseph Lyons', hughes:'Billy Hughes', deakin:'Alfred Deakin', barton:'Edmund Barton', cook:'Joseph Cook', fisher:'Andrew Fisher',
  reid:'George Reid', watson:'Chris Watson', bruce:'Stanley Bruce', scullin:'James Scullin', page:'Earle Page', fadden:'Arthur Fadden', mcewen:'John McEwen' };
/* British kings and queens, by the name people know (Charlie for Charles) */
const MONARCH = { william:'King William', henry:'King Henry VIII', edward:'King Edward', richard:'King Richard III', john:'King John',
  george:'King George', james:'King James', charles:'King Charles III', charlie:'King Charles III', victoria:'Queen Victoria',
  elizabeth:'Queen Elizabeth II', mary:'Queen Mary', anne:'Queen Anne', matilda:'Empress Matilda', stephen:'King Stephen',
  harold:'King Harold', alfred:'Alfred the Great' };
/* first names that are also places people would know */
const FPLACE = { georgia:'a country and a US state', victoria:'an Australian state', jordan:'a country', sydney:'a city', adelaide:'a city',
  perth:'a city', darwin:'a city', hobart:'a city', florence:'a city in Italy', paris:'a city', london:'a city', rome:'a city', milan:'a city in Italy',
  york:'a city in England', brooklyn:'part of New York', austin:'a city in Texas', dallas:'a city in Texas', phoenix:'a city in Arizona',
  denver:'a city in Colorado', madison:'a city in Wisconsin', dakota:'two US states', carolina:'two US states', virginia:'a US state',
  savannah:'a city in Georgia, USA', india:'a country', kenya:'a country', chelsea:'part of London', camden:'part of London',
  vienna:'a city in Austria', sofia:'a city in Bulgaria', santiago:'a city in Chile', lima:'a city in Peru', cairo:'a city in Egypt',
  lincoln:'a city in England', chester:'a city in England', preston:'a city in England', kent:'a county in England', devon:'a county in England',
  kerry:'a county in Ireland', shannon:'a river in Ireland', asia:'a continent', africa:'a continent', america:'a continent' };
const BODY_HIDDEN = L('arm leg ear eye lip hip toe chin shin knee nose hand neck back heel nail skin hair lung brow cheek palm wrist ankle thumb');
const TWO_WORDS = new Set(L('am an as at be by do go he hi if in is it me my no of oh ok on or so to up us we ox ax'));
const SYMBOLS = new Set(L('He Li Be Ne Na Mg Al Si Cl Ar Ca Fe Co Ni Cu Zn Ag Sn Au Hg Pb Pt Ra Rn Kr Xe Br Mn Cr Ti'));
/* foods and drinks found inside a name (Graham has ham, Oliver has olive); longest
   first, so Pearce is pear rather than pea */
const FOOD_HIDDEN = L('ham egg pea pear bun tea jam rice corn bean lime fig nut oat plum kiwi taco cake tart beef pork chip bread toast honey milk salt mint naan roti pho sushi ramen udon soy tofu kale leek yam olive melon lemon mango apple berry grape peach curry pasta pizza soup stew nori miso fudge scone bagel bacon chilli bao laksa satay pie avo parma snag milo boba chai cola soda latte mocha')
  .sort((a, b) => b.length - a.length);
/* the calculator buttons everyone knows from Year 9 */
const TRIG = L('sin cos tan log');
const MONTH_SHORT = L('jan feb mar apr may jun jul aug sep oct nov dec');
/* school subjects the way people say them (George has geo, Stuart has art) */
const SUBJECT_HIDDEN = L('art geo bio chem math music drama dance latin french');
/* names that are a word spelled backwards: Leon is noel, Reed is deer, Kramer is remark */
const BACKWARDS = new Set(L('mia liam leon kay may lia ria pam pat don dom ned nat tam rae tod ewa lee yan nam enid emil neve nevaeh tao dennis kees lin wang ward reed smart tang gan pan yap wolf pool keel bard moor kramer gal mart'));
/* the 2026 Formula 1 grid, by the names people know them by (update each season) */
const F1_FIRST = { max:'Max Verstappen', isack:'Isack Hadjar', liam:'Liam Lawson', arvid:'Arvid Lindblad', charles:'Charles Leclerc',
  lewis:'Lewis Hamilton', george:'George Russell', kimi:'Kimi Antonelli', lando:'Lando Norris', oscar:'Oscar Piastri',
  fernando:'Fernando Alonso', lance:'Lance Stroll', pierre:'Pierre Gasly', franco:'Franco Colapinto', alex:'Alex Albon',
  alexander:'Alex Albon', carlos:'Carlos Sainz', esteban:'Esteban Ocon', ollie:'Ollie Bearman', oliver:'Ollie Bearman',
  nico:'Nico Hülkenberg', gabriel:'Gabriel Bortoleto', sergio:'Sergio Pérez', valtteri:'Valtteri Bottas' };
const F1_LAST = { verstappen:'Max Verstappen', hadjar:'Isack Hadjar', lawson:'Liam Lawson', lindblad:'Arvid Lindblad',
  leclerc:'Charles Leclerc', hamilton:'Lewis Hamilton', russell:'George Russell', antonelli:'Kimi Antonelli', norris:'Lando Norris',
  piastri:'Oscar Piastri', alonso:'Fernando Alonso', stroll:'Lance Stroll', gasly:'Pierre Gasly', colapinto:'Franco Colapinto',
  albon:'Alex Albon', sainz:'Carlos Sainz', ocon:'Esteban Ocon', bearman:'Ollie Bearman', hulkenberg:'Nico Hülkenberg',
  bortoleto:'Gabriel Bortoleto', perez:'Sergio Pérez', bottas:'Valtteri Bottas' };
/* two-letter country codes (.jp, the flag emoji) people would recognise: ones that
   look like the country's English name, so no DE for Germany or CH for Switzerland */
const COUNTRY_INIT = { au:'Australia', nz:'New Zealand', us:'USA', uk:'United Kingdom', ca:'Canada', fr:'France', it:'Italy',
  in:'India', br:'Brazil', jp:'Japan', cn:'China', kr:'South Korea', mx:'Mexico', nl:'Netherlands', sg:'Singapore',
  ph:'Philippines', th:'Thailand', vn:'Vietnam', pk:'Pakistan', gr:'Greece', pt:'Portugal', pl:'Poland', ar:'Argentina',
  eg:'Egypt', fj:'Fiji', id:'Indonesia', my:'Malaysia', ng:'Nigeria', ke:'Kenya', cl:'Chile', co:'Colombia', ru:'Russia',
  tr:'Turkey', ie:'Ireland' };

const sortKey = w => w.split('').sort().join('');
const WORD_KEYS = new Map(); for (const w of WORDS) if (!WORD_KEYS.has(sortKey(w))) WORD_KEYS.set(sortKey(w), w);
const lc = s => String(s || '').toLowerCase().replace(/[^a-z]/g, '');
const rev = s => s.split('').reverse().join('');

/* ── what a name could be "about" ─────────────────────────────────── */
/* level 1 (plain themes) and level 4 (wordplay). `id` is the category; `how`
   is the short reason shown per person once a group is solved. */
export function nameFeatures(first, last){
  const f = lc(first), l = lc(last), out = [];
  const add = (lv, id, label, how) => out.push({ lv, id, label, how });
  if (!f || !l) return out;
  if (FLOWERS.has(f)) add(1, 'flower', 'First names that are flowers or plants');
  if (GEMS.has(f)) add(1, 'gem', 'First names that are gems');
  if (MONTHS.has(f)) add(1, 'month', 'First names that are months');
  if (JOBS.has(l)) add(1, 'job', 'Surnames that are jobs');
  if (COLOURS.has(l)) add(1, 'colour', 'Surnames that are colours');
  if (BIRDS.has(l)) add(1, 'bird', 'Surnames that are birds');
  else if (ANIMALS.has(l)) add(1, 'animal', 'Surnames that are animals');
  if (PLACES.has(l)) add(1, 'place', 'Surnames that are places');
  if (POP[f]) add(1, 'pop', 'First name shared with a famous singer', POP[f]);
  if (MONARCH[f]) add(1, 'monarch', 'Share a first name with a British king or queen', MONARCH[f]);
  if (FPLACE[f]) add(1, 'fplace', 'First names that are also places', FPLACE[f]);
  if (PM_FIRST[f] || PM_LAST[l]) add(1, 'pm', 'Share a name with an Australian prime minister', PM_LAST[l] || PM_FIRST[f]);
  if (F1_FIRST[f] || F1_LAST[l]) add(1, 'f1', 'Share a name with a 2026 F1 driver', F1_LAST[l] || F1_FIRST[f]);
  if (f.length === 3) add(1, 'three', 'Three-letter first names');
  if (f.length >= 8) add(1, 'long', 'First names with eight or more letters', f.length + ' letters');
  /* the same sound, spelt two ways: a nice pair of red herrings */
  if (f.length >= 3 && f.endsWith('ie')) add(1, 'ie', 'First names ending in -ie');
  else if (f.length >= 3 && f.endsWith('y')) add(1, 'yend', 'First names ending in -y');
  if (l.length >= 5 && l.endsWith('son')) add(1, 'son', 'Surnames ending in -son');
  if (l.length <= 2) add(1, 'shortsur', 'Two-letter surnames');
  if (f.length >= 4 && f[0] === f[f.length - 1]) add(4, 'bookend', 'First name starts and ends with the same letter', f[0].toUpperCase() + '…' + f[0]);
  if (/(.)\1/.test(f)) add(1, 'double', 'A double letter in their first name', (f.match(/(.)\1/) || [''])[0]);
  if (WORDY.has(l) && !JOBS.has(l) && !COLOURS.has(l) && !ANIMALS.has(l)) add(1, 'wordsur', 'Surnames that are everyday words');
  if (WORD_FIRST.has(f) && !FLOWERS.has(f) && !GEMS.has(f) && !MONTHS.has(f)) add(1, 'wordfirst', 'First names that are also everyday words');
  /* wordplay */
  /* inside the name (Gil-bert, Wil-liam), or at the start with a good part left over (Chris-topher) */
  const nick = NICK.find(n => n.length >= 4 && f.includes(n) && f.length - n.length >= (f.startsWith(n) ? 4 : 2));
  if (nick) add(4, 'hiddenname', 'Another name hidden in their first name', nick[0].toUpperCase() + nick.slice(1));
  const whole = f + l;
  const ani = ANIMALS_HIDDEN.find(a => { const i = whole.indexOf(a); return i >= 0 && a !== f && a !== l && !(ANIMALS.has(l) && l.includes(a)); });
  if (ani) add(4, 'hiddenanimal', 'An animal hidden in their name', ani);
  const word = f.length >= 3 && WORD_KEYS.get(sortKey(f));
  if (word && word !== f) add(4, 'anagram', 'First name is an anagram of a word', word);
  if (f.length >= 3 && f === rev(f)) add(4, 'palindrome', 'First name reads the same backwards');
  if (f[0] === l[0]) add(4, 'alliter', 'Matching initials', f[0].toUpperCase() + '.' + l[0].toUpperCase() + '.');
  if (l.charCodeAt(0) - f.charCodeAt(0) === 1) add(4, 'abc', 'Initials are next to each other in the alphabet', f[0].toUpperCase() + l[0].toUpperCase());
  const sym = f[0].toUpperCase() + l[0];
  if (SYMBOLS.has(sym)) add(4, 'element', 'Initials spell a chemical symbol', sym);
  const body = BODY_HIDDEN.find(b => { const i = whole.indexOf(b); return i >= 0 && b !== f && b !== l; });
  if (body) add(4, 'hiddenbody', 'A body part hidden in their name', body);
  if (f.length >= 3 && f[f.length - 1] === l[0]) add(4, 'chain', 'First name ends with the letter their surname starts with',
    f[f.length - 1].toUpperCase());
  if (TWO_WORDS.has(f[0] + l[0])) add(4, 'initword', 'Initials spell a word', (f[0] + l[0]).toUpperCase());
  const country = COUNTRY_INIT[f[0] + l[0]];
  if (country) add(4, 'country', 'Initials are a country code', (f[0] + l[0]).toUpperCase() + ' (' + country + ')');
  /* more things to find inside the whole name */
  const food = FOOD_HIDDEN.find(w => whole.includes(w));
  if (food) add(4, 'food', 'A food or drink in their name', food);
  const trig = TRIG.find(w => whole.includes(w));
  if (trig) add(4, 'trig', 'sin, cos, tan or log in their name', trig);
  const mon = !MONTHS.has(f) && !MONTHS.has(l) && MONTH_SHORT.find(m => whole.includes(m));
  if (mon) add(4, 'monthhid', 'A month (Jan, Feb…) hidden in their name', mon[0].toUpperCase() + mon.slice(1));
  const subj = SUBJECT_HIDDEN.find(s => whole.includes(s));
  if (subj) add(4, 'schoolhid', 'A school subject hidden in their name', subj);
  const back = [f, l].find(x => BACKWARDS.has(x));
  if (back) add(4, 'backwards', 'A name that spells a word backwards', rev(back));
  return out;
}

/* the short reason one person is in a name group ("emu", "G.G."), worked out
   when the puzzle is shown, from the name they go by then; nothing is stored.
   Empty if the group isn't a wordplay one, or the name no longer fits. */
export function howFor(groupId, name){
  const id = String(groupId || '').replace(/^n:/, '');
  const parts = String(name || '').trim().split(/\s+/);
  const f = nameFeatures(parts[0], parts.slice(1).join(' ')).find(x => x.id === id);
  return f && f.how ? f.how : '';
}

/* ── the timetable side ─────────────────────────────────────────── */
const NOT_A_SUBJECT = /\b(sport|study|wellbeing|mentor|roll ?call|homeroom|pastoral|assembly|tutorial|recess|lunch|break|private|band|choir|ensemble|orchestra|club|co-?curricular|extra-?curricular|enrichment|homework|support|carnival|excursion|camp|monday|tuesday|wednesday|thursday|friday)\b/i;
const TOO_COMMON = /^english\b|^mathematics$|^maths?$|^religion|^studies of religion/i;
export const cleanSubject = name => String(name || '')
  .replace(/\s*\b(yr|year)\s*\.?\s*\d{1,2}\b\s*$/i, '')
  .replace(/^\d{1,2}\s*[A-Za-z]{2,}[A-Za-z0-9]*(?:\s+[A-Za-z]?\d{1,2})?\s+(?=\S)/, '')
  .replace(/^[\s:\-–—]+/, '').trim();
/* what a whole timetable says about someone, like Daily Guess Who's hints (Years 11 and 12) */
const SCIENCE = /\b(physics|chemistry|biology|earth (?:and|&) environmental|investigating science|science extension)\b/i;
const MATHS = /\bmath/i;
const EXTENSION = /\bextension\b|\bext\.?\s?[12]\b/i;
const ARTS = /\b(visual arts?|music|drama|dance|photograph|ceramics|visual design)\b/i;
const TECH = /\b(software|engineering studies|design and technology|design & technology|food technology|industrial technology|information|computing|enterprise computing|textiles)\b/i;
const LANGUAGE = /\b(french|japanese|chinese|mandarin|italian|german|spanish|indonesian|korean|latin|greek|arabic|vietnamese|hindi|modern greek)\b/i;
const PROFILES = {
  'p:nomaths': { label: "Don't take any maths",              about: MATHS,     test: s => !s.some(x => MATHS.test(x)) },
  'p:nosci':   { label: "Don't take any science",            about: SCIENCE,   test: s => !s.some(x => SCIENCE.test(x)) },
  'p:sci3':    { label: 'Take three sciences',               about: SCIENCE,   test: s => s.filter(x => SCIENCE.test(x)).length >= 3 },
  'p:ext2':    { label: 'Take two or more extension subjects', about: EXTENSION, test: s => s.filter(x => EXTENSION.test(x)).length >= 2 },
  'p:lang':    { label: 'Take a language',                   about: LANGUAGE,  test: s => s.some(x => LANGUAGE.test(x)) },
  'p:arts':    { label: 'Take an arts subject (art, music, drama or dance)', about: ARTS, test: s => s.some(x => ARTS.test(x)) },
  'p:tech':    { label: 'Take a technology subject',          about: TECH,      test: s => s.some(x => TECH.test(x)) }
};
const profileHas = (t, id) => PROFILES[id].test([...t.subjects]);
/* one timetable → { subjects:Set, codes:Set, teachers:Set, classes:[{code, subject, teacher}] } */
export function readTimetable(raw){
  const rows = Array.isArray(raw) ? raw : (raw && (raw.timetable || raw.Timetable)) || [];
  const t = { subjects: new Set(), codes: new Set(), teachers: new Set(), classes: [] };
  for (const r of rows){
    const s = cleanSubject(r.CourseName || r.courseName || r.Course || '');
    if (!s || NOT_A_SUBJECT.test(s) || !/[A-Za-z]{3,}/.test(s)) continue;
    const code = String(r.ClassCode || r.classCode || '').trim();
    const teacher = String(r.TeacherName || r.TeacherFullName || r.Teacher || r.StaffName || '').replace(/\s+/g, ' ').trim();
    t.subjects.add(s);
    if (teacher) t.teachers.add(teacher);
    if (code && !t.codes.has(code)){ t.codes.add(code); t.classes.push({ code, subject: s, teacher }); }
  }
  return t;
}

/* ── seeded helpers ─────────────────────────────────────────────── */
export function hashStr(s){ let h = 2166136261 >>> 0; for (let i = 0; i < s.length; i++){ h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
function rng(seed){ let a = seed >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a);
  t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const shuffle = (a, r) => { a = a.slice(); for (let i = a.length - 1; i > 0; i--){ const j = (r() * (i + 1)) | 0; [a[i], a[j]] = [a[j], a[i]]; } return a; };
async function eachLimited(list, n, fn){ let i = 0; await Promise.all(Array.from({ length: Math.min(n, list.length) }, async () => { while (i < list.length) await fn(list[i++]); })); }

/*
 * Make a puzzle.
 *   people   [{ email, first, last, name }]  the year, by the names people know them by
 *   getTT    async email → raw timetable    (the school API, as the server account)
 *   getRoster async code → [emails]         (a class's students)
 *   seed     a number (from the date and year)
 * Returns { groups:[{ lv, label, kind, names:[...], how:[...] }] } or null.
 */
/* a teacher as a timetable gives them ("kiyoka.kubo@det…", "Doyle, Mr R") as a name to show */
const titleCase = s => String(s).split(/[-\s]+/).filter(Boolean).map(p => p[0].toUpperCase() + p.slice(1).toLowerCase()).join(' ');
export function tidyTeacher(t){
  const s = String(t || '').trim();
  if (s.includes('@')){ const p = s.split('@')[0].split('.').filter(Boolean);
    return p.length >= 2 ? titleCase(p[0]) + ' ' + titleCase(p[1].replace(/\d+$/, '')) : titleCase(s.split('@')[0].replace(/[._]+/g, ' ').replace(/\d+$/, '')); }
  const m = s.match(/^([^,]+),\s*(.+)$/);
  return m ? m[2].trim() + ' ' + m[1].trim() : s;
}
/* avoid: the categories used lately, as a Map of id → days ago (a Set counts as yesterday).
   usedBy: who each category has used lately, as a Map of id → Map of email → days ago. A
   category used in the last AVOID_DAYS days is left out (in the first tier); within a
   category, the people it has used least lately are picked first, so the same four
   don't keep coming back together. */
export const AVOID_DAYS = 10, PEOPLE_DAYS = 60;
/* recentMix: Triplets' last few days, as [{ ago, tt }] (tt: how many of its groups came from timetables) */
export async function makeQuartets({ size = 4, people, getTT, getRoster, seed, year, avoid = new Map(), usedBy = new Map(), teacherName = tidyTeacher, onTimetable, known = null, sampleSize = 36, rosterMax = 8, fetchMax = 200, deadline = Date.now() + 40000, recentMix = [] }){
  const senior = Number(year) >= 11, K = size;          // K groups of K people (4 for Quartets, 3 for Triplets)
  const r = rng(seed), byEmail = new Map(people.map(p => [p.email, p])), inYear = new Set(byEmail.keys());
  if (avoid instanceof Set) avoid = new Map([...avoid].map(id => [id, 1]));
  const n = people.length;
  if (n < 24) return null;
  let fetches = 0;
  const tts = new Map();
  const loadTT = async emails => {
    const want = emails.filter(e => !tts.has(e)).slice(0, Math.max(0, fetchMax - fetches));
    fetches += want.length;
    await eachLimited(want, 8, async e => { try { const raw = await getTT(e); tts.set(e, readTimetable(raw)); if (onTimetable) onTimetable(e, raw); } catch { tts.set(e, null); } });
  };

  /* 1. a sample of timetables: which subjects are common, which classes to read */
  const sample = shuffle(people.map(p => p.email).filter(e => !known || known.has(e)), r).slice(0, sampleSize);      // known: the only ones whose timetables can be read
  await loadTT(sample);
  const got = sample.map(e => tts.get(e)).filter(t => t && t.subjects.size);
  /* Too few timetables to go on (the school's system is down), or the school API
     handed back one account's timetable for everyone: no timetable groups today,
     only name themes, which need no timetables at all. */
  const sigs = new Map(); got.forEach(t => { const k = [...t.codes].sort().join(); sigs.set(k, (sigs.get(k) || 0) + 1); });
  const ttOK = got.length >= 8 && Math.max(...sigs.values()) <= got.length / 2;
  const share = new Map();
  got.forEach(t => t.subjects.forEach(s => share.set(s, (share.get(s) || 0) + 1)));
  const okSubject = s => !TOO_COMMON.test(s) && (share.get(s) || 0) / got.length <= 0.35;
  const classes = new Map();
  if (ttOK) got.forEach(t => t.classes.forEach(c => { if (okSubject(c.subject) && !classes.has(c.code)) classes.set(c.code, c); }));
  /* rosters for a spread of subjects */
  const bySubj = new Map(); for (const c of classes.values()) (bySubj.get(c.subject) || bySubj.set(c.subject, []).get(c.subject)).push(c);
  const pickCls = []; for (const list of shuffle([...bySubj.values()], r)){ pickCls.push(shuffle(list, r)[0]); if (pickCls.length >= rosterMax) break; }
  /* seniors: the science, extension and language classes too (common or not), so
     "three sciences" and "two extensions" can be read straight off the class lists */
  if (senior && ttOK){
    const extra = new Map();
    got.forEach(t => t.classes.forEach(c => { if ((SCIENCE.test(c.subject) || EXTENSION.test(c.subject) || LANGUAGE.test(c.subject)) &&
      !pickCls.some(x => x.code === c.code) && !extra.has(c.code)) extra.set(c.code, { ...c }); }));
    pickCls.push(...shuffle([...extra.values()], r).slice(0, 8));
  }
  await eachLimited(pickCls, 6, async c => { fetches++;
    try { c.members = new Set((await getRoster(c.code)).map(e => String(e).toLowerCase()).filter(e => inYear.has(e))); } catch { c.members = new Set(); } });

  /* 2. every category, with who's known to be in it */
  const cats = new Map();
  const cat = (id, lv, label, kind, extra) => cats.get(id) || cats.set(id, Object.assign({ id, lv, label, kind, members: new Set(), how: new Map() }, extra)).get(id);
  for (const p of people) for (const f of nameFeatures(p.first, p.last)){
    const c = cat('n:' + f.id, f.lv, f.label, 'name'); c.members.add(p.email); if (f.how) c.how.set(p.email, f.how);
  }
  for (const c of pickCls){
    if (!c.members || c.members.size < 5 || !okSubject(c.subject) && !EXTENSION.test(c.subject)) continue;
    const sc = cat('s:' + c.subject, 2, 'Take ' + c.subject, 'subject', { subject: c.subject }); c.members.forEach(e => sc.members.add(e));
    cat('c:' + c.code, 3, 'In the same ' + c.subject + ' class', 'class', { code: c.code, subject: c.subject, members: c.members });
    if (c.teacher){ const tc = cat('t:' + c.teacher, 3, 'Taught by ' + teacherName(c.teacher), 'teacher', { teacher: c.teacher, subjects: new Set() });
      tc.subjects.add(c.subject); c.members.forEach(e => tc.members.add(e)); }
  }
  /* seniors: what whole timetables say. Everyone whose timetable has been read
     counts, and the class lists add more: someone on three science lists takes
     three sciences. How common each is comes from the timetables read. */
  if (senior && ttOK){
    const read = [...tts.entries()].filter(([, t]) => t && t.subjects.size);
    const onLists = (re, k) => { const m = new Map();
      pickCls.forEach(c => { if (c.members && re.test(c.subject)) c.members.forEach(e => { const s = m.get(e) || new Set(); s.add(c.subject); m.set(e, s); }); });
      return [...m].filter(([, s]) => s.size >= k).map(([e]) => e); };
    for (const [id, pf] of Object.entries(PROFILES)){
      const c = cat(id, 3, pf.label, 'profile', { about: pf.about });
      read.forEach(([e, t]) => { if (profileHas(t, id)) c.members.add(e); });
      if (id === 'p:sci3') onLists(SCIENCE, 3).forEach(e => c.members.add(e));
      if (id === 'p:ext2') onLists(EXTENSION, 2).forEach(e => c.members.add(e));
      if (id === 'p:lang') onLists(LANGUAGE, 1).forEach(e => c.members.add(e));
      c.share = read.length ? read.filter(([, t]) => profileHas(t, id)).length / read.length : 1;
    }
  }
  const usable = [...cats.values()].filter(c => c.kind === 'profile' ? c.members.size >= 5 && c.share <= 0.45 && c.share > 0
    : c.members.size >= (c.kind === 'name' ? 5 : 6) && c.members.size <= n * 0.45);
  if (usable.length < 4) return null;
  /* how many of each category's people it hasn't used in the last two months */
  usable.forEach(c => { const m = usedBy.get(c.id); c.fresh = m ? [...c.members].filter(e => !(m.get(e) <= PEOPLE_DAYS)).length : c.members.size; });

  /* does this person fit this category? names exactly; timetables from their own timetable */
  const fits = (e, c) => {
    if (c.kind === 'name') return c.members.has(e);
    if (c.members.has(e)) return true;
    const t = tts.get(e); if (!t) return null;                       // unknown
    if (c.kind === 'subject') return t.subjects.has(c.subject);
    if (c.kind === 'class') return t.codes.has(c.code);
    if (c.kind === 'teacher') return t.teachers.has(c.teacher);
    if (c.kind === 'profile') return profileHas(t, c.id);
    return false;
  };
  const first = e => lc(byEmail.get(e).first), last = e => lc(byEmail.get(e).last);

  /* Look for a puzzle tier by tier (TIERS, below): the proper difficulty band
     first, then looser ones, then any four that work together, and last of all
     name themes only, which need no timetables. The last always finds one in a
     real year, so there's a puzzle every day. Each tier gets a fresh fetch
     allowance on top of what's been read so far, within the time limit. */
  /* Triplets: the day's mix first, how many of the three groups come from timetables (none, one or two), never
     yesterday's and seldom the day before's. Left to itself the draw drifts to two timetable groups and one name
     group day after day: timetable categories outnumber name ones, the big ones never run short of fresh people,
     and their people share more subjects, so they win on red herrings. If the day's mix can't be made, the tiers
     are tried again without it. */
  let mix = null;
  if (K === 3 && ttOK){
    const w = [0.3, 0.4, 0.3];
    recentMix.forEach(d => { if (d.tt >= 0 && d.tt <= 2) w[d.tt] *= d.ago <= 1 ? 0 : d.ago === 2 ? 0.4 : 1; });
    const sum = w[0] + w[1] + w[2];
    if (sum > 0){ let x = r() * sum; mix = 0; while (mix < 2 && x >= w[mix]){ x -= w[mix]; mix++; } }
  }
  const plan = TIERS.map((tier, base) => ({ tier, base }));
  if (mix != null) plan.unshift(...TIERS.slice(0, 6).map((t, base) => ({ tier:Object.assign({}, t, { mix }), base })));
  let best = null, tierUsed = -1, mixUsed = null;
  for (let pi = 0; pi < plan.length && !best; pi++){
    const { tier, base } = plan[pi];
    if (!tier.names && !ttOK) continue;                                // timetable tiers need timetables
    const budget = fetches + (pi === 0 ? fetchMax : Math.round(fetchMax / 2));
    best = await search(tier, budget);
    if (best){ tierUsed = base; mixUsed = tier.mix ?? null; }
  }
  if (!best) return null;
  /* level 1 to 4 by how hard each group is */
  const ordered = best.groups.slice().sort((a, b) => hardness(a.c) - hardness(b.c));
  return { herrings: best.score, tier: tierUsed, mix, mixKept: mix == null || mixUsed === mix, hardness: ordered.reduce((a, g) => a + hardness(g.c), 0), groups: ordered.map((g, i) => ({
    lv: i + 1, id: g.c.id, label: g.c.label, kind: g.c.kind,
    emails: g.m,                                                    // kept on the server only, so a later name change shows
    names: g.m.map(e => byEmail.get(e).name),
    how: g.m.map(e => g.c.how.get(e) || '')
  })) };

  async function search(tier, budget){
  /* names-only, as a last resort: if a timetable can't be read, the roster (which
     already leaves out anyone known to have no classes) is trusted */
  const trust = !!tier.trust, late = () => !trust && Date.now() > deadline;   // the last resort runs whatever the time (it reads nothing new)
  let best = null;
  const maxTries = trust ? 4000 : tier.any ? 400 : 160;                // the last resort reads nothing, so it can try far more
  for (let draw = 0, tries = 0; draw < maxTries * 40 && tries < maxTries && !late(); draw++){
    if (fetches >= budget && !trust) break;
    const chosen = pickFour(usable, r, avoid, tier, K);
    if (!chosen) continue;
    tries++;
    /* four people each, who fit their own group and none of the other three */
    const taken = new Set(), groups = [];
    let ok = true;
    for (const c of chosen){
      /* rule people out on what's free to check first (names), then read timetables */
      const clash = e => groups.some(g => g.m.some(x => first(x) === first(e) || last(x) === last(e)));
      /* who this category has used lately, and how long ago (never: as long ago as can be) */
      const ago = e => { const m = usedBy.get(c.id); const d = m && m.get(e); return d == null ? 999 : d; };
      const pool = shuffle([...c.members].filter(e => !taken.has(e) && !clash(e) &&
          chosen.every(o => o === c || o.kind !== 'name' || !o.members.has(e))), r)
        .sort((a, b) => Math.min(ago(b), PEOPLE_DAYS) - Math.min(ago(a), PEOPLE_DAYS)        // the least used lately first
          || (tts.has(b) ? 1 : 0) - (tts.has(a) ? 1 : 0));                                   // then already-read timetables
      if (pool.length < K){ ok = false; break; }
      const picked = [];
      for (let i = 0; i < pool.length && picked.length < K; i += 8){
        const batch = pool.slice(i, i + 8);
        if (ttOK && fetches < budget && Date.now() < deadline) await loadTT(batch.slice(0, Math.max(0, budget - fetches)));
        for (const e of batch){
          if (picked.length >= K) break;
          const t = tts.get(e);
          if (t ? !t.subjects.size : !trust) continue;                       // need their timetable, and real classes in it
          if (chosen.some(o => o !== c && fits(e, o) !== false)) continue;
          if (picked.some(x => first(x) === first(e) || last(x) === last(e))) continue;
          picked.push(e);
        }
        if (fetches >= budget && !trust) break;
      }
      if (picked.length < K){ ok = false; break; }
      /* stale: three or four of the same people this category had in the last two months */
      picked.forEach(e => taken.add(e)); groups.push({ c, m: picked, stale: picked.filter(e => ago(e) <= PEOPLE_DAYS).length >= 3 });
    }
    if (!ok) continue;
    const all = groups.flatMap(g => g.m);
    /* no rival: no other name theme takes in four of the sixteen, and no first initial four times over */
    /* (Triplets: three of the nine sharing another theme is a red herring; four would be a rival) */
    const rival = usable.some(c => c.kind === 'name' && !chosen.includes(c) && all.filter(e => c.members.has(e)).length >= 4);
    const initials = new Map(); all.forEach(e => initials.set(first(e)[0], (initials.get(first(e)[0]) || 0) + 1));
    if (rival || [...initials.values()].some(k => k >= 4)) continue;
    /* red herrings: other categories three of them share, across groups */
    const herrings = usable.filter(c => !chosen.includes(c) && all.filter(e => fits(e, c) === true).length === 3).length;
    /* the best: red herrings, less a lot for each group that's a rerun of a recent one */
    const stale = groups.filter(g => g.stale).length, score = Math.min(herrings, 3) - 2.5 * stale;
    if (!best || score > best.rank) best = { groups, score:Math.min(herrings, 3), rank:score };
    if (best.score >= 2 && !stale) break;
  }
  return best;
  }
}

/* ── choosing four categories ─────────────────────────────────────
   Any mix, so there's no pattern to learn (one day two name themes and a
   teacher, another a subject, a class and two kinds of wordplay), but every
   day lands in the same difficulty band, with at least one way in. */
const HARD = {
  /* easy: you can see it in the name */
  'n:shortsur': 1, 'n:three': 1, 'n:alliter': 1.25, 'n:flower': 1.25, 'n:gem': 1.25, 'n:month': 1.25, 'n:colour': 1.25, 'n:double': 1.5,
  'n:wordsur': 1.5, 'n:wordfirst': 1.5, 'n:job': 1.75, 'n:animal': 1.75, 'n:bird': 1.75, 'n:pop': 1.75,
  'n:long': 1.25, 'n:ie': 1.5, 'n:yend': 1.5, 'n:son': 1.5,
  /* medium: a bit of knowledge, or a second look */
  'n:place': 2.25, 'n:fplace': 1.75, 'n:monarch': 2.25, 'n:pm': 2.5, 'n:f1': 2.5, 'n:bookend': 2.5, 'n:palindrome': 2.5, 'n:initword': 3.75,
  /* hard: wordplay */
  'n:abc': 3.75, 'n:country': 3, 'n:element': 3.75, 'n:hiddenname': 3.25, 'n:chain': 3.5, 'n:food': 3.5, 'n:monthhid': 3.5, 'n:schoolhid': 3.5,
  'n:hiddenanimal': 3.75, 'n:hiddenbody': 3.75, 'n:trig': 3.75, 'n:backwards': 3.75, 'n:anagram': 4 };
/* a broad kind of subject is easy; one subject is middling; one class or one teacher is the hardest */
const PROFILE_HARD = { 'p:tech': 1.25, 'p:arts': 1.25, 'p:lang': 1.25, 'p:nomaths': 1.5, 'p:nosci': 1.5, 'p:sci3': 2, 'p:ext2': 2 };
export const hardness = c => c.kind === 'subject' ? 2.25 : c.kind === 'teacher' ? 3.5 : c.kind === 'class' ? 3.75
  : c.kind === 'profile' ? PROFILE_HARD[c.id] || 2 : HARD[c.id] || 3;
/* letter puzzles on the initials (next in the alphabet, spell a word, a chemical symbol) count as
   very hard, and a day has one of them at most: two on one day was too much */
const INITIALS = new Set(['n:abc', 'n:initword', 'n:element']);
const family = c => c.kind === 'profile' ? 'profile' : c.kind !== 'name' ? 'timetable' : INITIALS.has(c.id) ? 'initials' : hardness(c) <= 2 ? 'theme' : 'wordplay';
export const BAND = [8.5, 11];                        // the four together (e.g. 1.25 + 2.25 + 3.25 + 3.75 is 10.5)
/* how picky to be, in order; a day uses the first that finds a puzzle (almost
   always the first). Even the loosest keeps the rules that make a puzzle fair:
   each person fits only their own group, no two groups about the same thing,
   no fifth theme hiding in the sixteen. */
export const TIERS = [
  { band: BAND, easiest: 1.75, hardest: 3, avoid: AVOID_DAYS, fresh: true },   // the proper one: nothing from the last ten days, nor the same people
  { band: BAND, easiest: 1.75, hardest: 3, avoid: AVOID_DAYS },         // the same, even if a category has few new people left
  { band: BAND, easiest: 1.75, hardest: 3, avoid: 5 },                  // the same, allowing anything not seen for five days
  { band: BAND, easiest: 1.75, hardest: 3, avoid: false },              // the same, even if a category was used lately
  { band: [8, 11.5], easiest: 2, hardest: 2.75, avoid: false },
  { band: [7.5, 12], easiest: 2.25, hardest: 2.5, avoid: false },
  { any: true, avoid: false },                                          // any four that work together
  { any: true, avoid: false, names: true },                             // name themes only
  { any: true, avoid: false, names: true, trust: true }                 // …trusting the roster if timetables can't be read
];
/* Triplets: three groups, and an easier day (the band and the hardest group scaled down) */
const scaleTier = (t, K) => K >= 4 || t.any ? t : Object.assign({}, t, { band: t.band.map(b => b * 0.68), hardest: Math.min(t.hardest, 2.5) });
function pickFour(usable, r, avoid, tier = TIERS[0], K = 4){
  tier = scaleTier(tier, K);
  const chosen = [], fam = {};
  /* timetable groups: usually two at most, now and then three; or exactly the day's mix (Triplets) */
  const maxTT = tier.names ? 0 : tier.mix != null ? tier.mix : r() < .15 ? 3 : 2, maxName = tier.mix != null ? K - tier.mix : K;
  const tt = x => x.kind !== 'name', specific = x => x.kind === 'class' || x.kind === 'teacher';
  for (const c of shuffle(usable, r)){
    if (tier.names && c.kind !== 'name') continue;
    if (c.kind === 'name' && chosen.filter(o => o.kind === 'name').length >= maxName) continue;
    if (tier.avoid && avoid && avoid.has(c.id) && avoid.get(c.id) <= tier.avoid) continue;     // used lately: left out
    if (tier.fresh && c.fresh != null && c.fresh < 4) continue;                                 // or it would be the same people again
    const f = family(c);
    if ((fam[f] || 0) >= (f === 'initials' ? 1 : tier.any ? 3 : 2)) continue;   // no more than two of a kind (one initials puzzle)
    if (c.kind === 'teacher' && chosen.some(o => o.kind === 'teacher')) continue;
    /* two timetable groups mustn't overlap: "Physics" and "a Physics class", or a Physics teacher */
    const subj = x => x.kind === 'teacher' ? [...x.subjects] : x.subject ? [x.subject] : [];
    if (c.kind !== 'name' && chosen.some(o => o.kind !== 'name' && subj(o).some(s => subj(c).includes(s)))) continue;
    /* nor a whole-timetable group with one about the same thing ("three sciences" and "Take Physics") */
    const clashes = (a, b) => a.kind === 'profile' && (b.kind === 'profile' ? a.about === b.about : subj(b).some(s => a.about.test(s)));
    if (chosen.some(o => clashes(c, o) || clashes(o, c))) continue;
    if (tt(c) && chosen.filter(tt).length >= maxTT) continue;
    if (specific(c) && chosen.some(specific)) continue;                    // one "same class" or "same teacher" at most
    chosen.push(c); fam[f] = (fam[f] || 0) + 1;
    if (chosen.length === K) break;
  }
  if (chosen.length < K) return null;
  if (tier.mix != null && chosen.filter(tt).length !== tier.mix) return null;
  if (tier.any) return chosen;
  const total = chosen.reduce((a, c) => a + hardness(c), 0), easiest = Math.min(...chosen.map(hardness));
  const hardest = Math.max(...chosen.map(hardness));
  if (total < tier.band[0] || total > tier.band[1] || easiest > tier.easiest || hardest < tier.hardest) return null;   // a way in, and a real level 4
  return chosen;
}
