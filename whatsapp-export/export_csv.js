const { Client, LocalAuth } = require('whatsapp-web.js');
const qrcode = require('qrcode-terminal');
const fs = require('fs');

const client = new Client({
    authStrategy: new LocalAuth(),
    puppeteer: {
        headless: true,
        protocolTimeout: 600000,
        args: ['--no-sandbox', '--disable-setuid-sandbox']
    }
});

function nettoyerTexte(texte) {
    if (!texte) return '';
    return String(texte)
        .replace(/[\r\n]+/g, ' | ')
        .replace(/"/g, '""')
        .trim();
}

function formaterDate(timestamp) {
    if (!timestamp) return '';
    const d = new Date(timestamp * 1000);
    return d.toLocaleDateString('fr-FR') + ' ' + d.toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' });
}

// Evite qu'une discussion bloquee n'arrete tout l'export
function avecDelai(promesse, ms = 30000) {
    let minuteur;
    const delai = new Promise((_, rejeter) => {
        minuteur = setTimeout(() => rejeter(new Error('Delai depasse')), ms);
    });
    return Promise.race([promesse, delai]).finally(() => clearTimeout(minuteur));
}

// client.getChats() rafraichit les metadonnees de chaque groupe et peut expirer :
// on ne recupere que les identifiants des discussions individuelles.
async function listerDiscussionsIndividuelles() {
    return client.pupPage.evaluate(() =>
        window.require('WAWebCollections').Chat.getModelsArray()
            .filter(c => ['c.us', 'lid'].includes(c.id.server))
            .map(c => c.id._serialized || c.id.$1)
    );
}

// contact.number peut contenir un identifiant interne WhatsApp (LID) :
// seul un id de type c.us correspond a un vrai numero de telephone.
function numeroTelephone(contact) {
    return contact && contact.id && contact.id.server === 'c.us' ? contact.id.user : '';
}

// Certains messages (position, etc.) ont une miniature base64 comme corps
function corpsMessage(m) {
    if (!m.body || /^[A-Za-z0-9+/=]{500,}$/.test(m.body)) return `[Media: ${m.type}]`;
    return m.body;
}

function resoudreNom(contact, chat) {
    if (contact && contact.name) return { nom: contact.name, source: 'Carnet' };
    if (chat && chat.name && !/^\+?\d[\d\s-]+$/.test(chat.name)) return { nom: chat.name, source: 'Discussion' };
    if (contact && contact.pushname) return { nom: contact.pushname, source: 'Pseudo' };
    return { nom: '', source: 'Inconnu' };
}

client.on('qr', (qr) => {
    console.log('\nScanne ce QR code avec WhatsApp (Appareils connectes) :\n');
    qrcode.generate(qr, { small: true });
});

client.on('ready', async () => {
    console.log('\nConnecte ! Recuperation des discussions et du carnet...');

    const idsDiscussions = await listerDiscussionsIndividuelles();
    const contacts = await client.getContacts();

    const numerosTraites = new Set();
    let echecs = 0;
    const lignes = [
        'Nom_Prenom;Numero;Source_Nom;Statut_Echange;Date_Dernier_Echange;Contexte_Messages'
    ];

    console.log(`Analyse de ${idsDiscussions.length} discussions individuelles...`);

    for (const [index, id] of idsDiscussions.entries()) {
        if (index > 0 && index % 50 === 0) console.log(`  ${index}/${idsDiscussions.length}`);
        try {
            const chat = await avecDelai(client.getChatById(id));
            const contact = await avecDelai(chat.getContact());
            const numero = numeroTelephone(contact);
            if (numero === '0') continue; // Compte systeme WhatsApp

            if (numero) numerosTraites.add(numero);

            const { nom, source } = resoudreNom(contact, chat);
            const messages = await avecDelai(chat.fetchMessages({ limit: 10 }));

            // Ignore uniquement si aucun nom/pseudo ET aucun message
            if (!nom && messages.length === 0) continue;

            const nomAffiche = nom || 'Sans nom';
            let statut = '';
            let dateDernier = formaterDate(chat.timestamp);
            let contexte = '';

            if (messages.length > 0) {
                statut = 'Messages visibles';
                const dernierMsg = messages[messages.length - 1];
                if (dernierMsg && dernierMsg.timestamp) {
                    dateDernier = formaterDate(dernierMsg.timestamp);
                }

                contexte = messages.map(m => {
                    const auteur = m.fromMe ? 'Moi' : 'Contact';
                    return `[${formaterDate(m.timestamp)}] ${auteur}: ${corpsMessage(m)}`;
                }).join(' // ');
            } else {
                statut = 'Historique vide-ephemere';
                contexte = 'Discussion presente mais vide (messages ephemeres ou historique supprime)';
            }

            lignes.push(
                `"${nettoyerTexte(nomAffiche)}";"${numero ? '+' + numero : ''}";"${source}";"${statut}";"${dateDernier}";"${nettoyerTexte(contexte)}"`
            );
        } catch (err) {
            // Discussion systeme ou corrompue : ignoree, mais comptee
            echecs++;
            if (echecs <= 5) console.warn(`  Discussion ignoree : ${err.message || err}`);
        }
    }

    // Ajout des contacts enregistres dans le carnet dont le fil a ete entierement supprime
    for (const contact of contacts) {
        const numero = numeroTelephone(contact);
        if (!contact.isUser || !numero || !contact.isMyContact) continue;
        if (numerosTraites.has(numero)) continue;

        const { nom, source } = resoudreNom(contact, null);
        if (!nom) continue;

        numerosTraites.add(numero);
        lignes.push(
            `"${nettoyerTexte(nom)}";"+${numero}";"${source}";"Contact carnet sans fil";"";"Discussion supprimee - Present dans le carnet"`
        );
    }

    const contenuCsv = '\uFEFF' + lignes.join('\n');
    fs.writeFileSync('contacts_echanges.csv', contenuCsv, 'utf8');

    console.log(`\nTermine ! ${lignes.length - 1} contacts exportes dans contacts_echanges.csv`);
    if (echecs > 0) console.log(`${echecs} discussions ignorees suite a une erreur`);
    await client.destroy();
    process.exit(0);
});

client.initialize();
