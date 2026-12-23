const { Client, LocalAuth } = require('whatsapp-web.js');
const qrcode = require('qrcode-terminal');
const fs = require('fs');

const client = new Client({
    authStrategy: new LocalAuth(),
    puppeteer: {
        headless: true,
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

    const chats = await client.getChats();
    const contacts = await client.getContacts();

    const chatsIndividuels = chats.filter(c => !c.isGroup);
    const numerosTraites = new Set();
    const lignes = [
        'Nom_Prenom;Numero;Source_Nom;Statut_Echange;Date_Dernier_Echange;Contexte_Messages'
    ];

    console.log(`Analyse de ${chatsIndividuels.length} discussions individuelles...`);

    for (const chat of chatsIndividuels) {
        try {
            const contact = await chat.getContact();
            const numero = contact.number || (chat.id && chat.id.user);
            if (!numero) continue;

            numerosTraites.add(numero);

            const { nom, source } = resoudreNom(contact, chat);
            const messages = await chat.fetchMessages({ limit: 10 });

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
                    const corps = m.body ? m.body : `[Media: ${m.type}]`;
                    return `[${formaterDate(m.timestamp)}] ${auteur}: ${corps}`;
                }).join(' // ');
            } else {
                statut = 'Historique vide-ephemere';
                contexte = 'Discussion presente mais vide (messages ephemeres ou historique supprime)';
            }

            lignes.push(
                `"${nettoyerTexte(nomAffiche)}";"+${numero}";"${source}";"${statut}";"${dateDernier}";"${nettoyerTexte(contexte)}"`
            );
        } catch (err) {
            // Ignore les discussions systeme ou corrompues
        }
    }

    // Ajout des contacts enregistres dans le carnet dont le fil a ete entierement supprime
    for (const contact of contacts) {
        if (!contact.isUser || !contact.number || !contact.isMyContact) continue;
        if (numerosTraites.has(contact.number)) continue;

        const { nom, source } = resoudreNom(contact, null);
        if (!nom) continue;

        lignes.push(
            `"${nettoyerTexte(nom)}";"+${contact.number}";"${source}";"Contact carnet sans fil";"";"Discussion supprimee - Present dans le carnet"`
        );
    }

    const contenuCsv = '\uFEFF' + lignes.join('\n');
    fs.writeFileSync('contacts_echanges.csv', contenuCsv, 'utf8');

    console.log(`\nTermine ! ${lignes.length - 1} contacts exportes dans contacts_echanges.csv`);
    await client.destroy();
    process.exit(0);
});

client.initialize();
