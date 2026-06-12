const fs = require('fs');
const path = require('path');

const srcDir = path.join(__dirname, 'src', 'app');

const methodMap = {
  // Auth & Profile
  login: 'authApi', loginWithTenant: 'authApi', switchTenant: 'authApi', getTenantInfo: 'authApi',
  forgotPassword: 'authApi', resetPassword: 'authApi', verifyEmail: 'authApi', resendVerification: 'authApi',
  getMe: 'authApi', updateMe: 'authApi', changePassword: 'authApi',
  getSuperadminTenants: 'authApi', getSuperadminTenant: 'authApi', createSuperadminTenant: 'authApi',
  suspendTenant: 'authApi', activateTenant: 'authApi',

  // Admin
  getAuditLogs: 'adminApi', getParametresSociete: 'adminApi', updateParametresSociete: 'adminApi',
  uploadLogoSociete: 'adminApi', deleteLogoSociete: 'adminApi',
  getUsers: 'adminApi', createUser: 'adminApi', updateUser: 'adminApi', resetUserPassword: 'adminApi',

  // Compta
  getComptes: 'comptaApi', createCompte: 'comptaApi', updateCompte: 'comptaApi', deleteCompte: 'comptaApi',
  getAxes: 'comptaApi', createAxe: 'comptaApi', updateAxe: 'comptaApi', deleteAxe: 'comptaApi',
  getEcritures: 'comptaApi', createEcriture: 'comptaApi',
  getClasses: 'comptaApi', getPcgPlan: 'comptaApi', getComptesGeneraux: 'comptaApi', getTauxTVA: 'comptaApi',
  getJournaux: 'comptaApi', getEcrituresGL: 'comptaApi', createEcritureGL: 'comptaApi', deleteEcritureGL: 'comptaApi',
  setPlanComptable: 'comptaApi', createCompteGeneral: 'comptaApi', updateCompteGeneral: 'comptaApi', createTauxTVA: 'comptaApi',
  getLignesNonLettrees: 'comptaApi', creerLettrage: 'comptaApi', supprimerLettrage: 'comptaApi',
  getSections: 'comptaApi', createSection: 'comptaApi', updateSection: 'comptaApi', deleteSection: 'comptaApi',
  getRepartitionByEcriture: 'comptaApi', createRepartition: 'comptaApi', deleteRepartition: 'comptaApi',
  getReglesRepartition: 'comptaApi', getRegleRepartition: 'comptaApi', createRegleRepartition: 'comptaApi',
  updateRegleRepartition: 'comptaApi', deleteRegleRepartition: 'comptaApi', duplicateRegleRepartition: 'comptaApi',
  simulerRepartition: 'comptaApi', executerRepartition: 'comptaApi', getExecutionsRepartition: 'comptaApi', getExecutionDetail: 'comptaApi',
  getPeriodes: 'comptaApi', createPeriode: 'comptaApi', cloturerPeriode: 'comptaApi', reouvrirPeriode: 'comptaApi',
  getExercices: 'comptaApi', getExercice: 'comptaApi', createExercice: 'comptaApi', updateExercice: 'comptaApi',
  previewCloture: 'comptaApi', executerCloture: 'comptaApi', annulerCloture: 'comptaApi',

  // Facturation
  getTiers: 'facturationApi', createTiers: 'facturationApi', updateTiers: 'facturationApi', deleteTiers: 'facturationApi',
  getFactures: 'facturationApi', createFacture: 'facturationApi', emettreFacture: 'facturationApi', annulerFacture: 'facturationApi',
  listPaiements: 'facturationApi', createPaiement: 'facturationApi', cancelPaiement: 'facturationApi', downloadFacturePdf: 'facturationApi',
  getAvoirs: 'facturationApi', getAvoir: 'facturationApi', createAvoir: 'facturationApi', updateAvoir: 'facturationApi', deleteAvoir: 'facturationApi',
  emettreAvoir: 'facturationApi', annulerAvoir: 'facturationApi', getPdfAvoir: 'facturationApi', getAvoirsParFacture: 'facturationApi',
  getFacturesEnRetard: 'facturationApi', envoyerRelance: 'facturationApi', getRelances: 'facturationApi', getTemplatesRelance: 'facturationApi', getRelancesParTiers: 'facturationApi',

  // Budget
  getBudgets: 'budgetApi', createBudget: 'budgetApi', getBudgetComparaison: 'budgetApi', lockBudget: 'budgetApi',
  listBudgetRevisions: 'budgetApi', createBudgetRevision: 'budgetApi', validerBudgetRevision: 'budgetApi', annulerBudgetRevision: 'budgetApi',

  // Rapports
  getBalance: 'rapportsApi', getResultat: 'rapportsApi', getBilan: 'rapportsApi', downloadFec: 'rapportsApi', getFecUrl: 'rapportsApi',
  getKPIs: 'rapportsApi', getRepartition: 'rapportsApi', getEvolution: 'rapportsApi', getMenu: 'rapportsApi',
  getPnlAnalytique: 'rapportsApi', getBalanceAnalytique: 'rapportsApi', getBudgetReelMultiPeriodes: 'rapportsApi', getEvolutionNvsN1: 'rapportsApi',
  exportPnlAnalytique: 'rapportsApi', exportBalanceAnalytique: 'rapportsApi', exportBudgetReel: 'rapportsApi', exportEcritures: 'rapportsApi', exportFactures: 'rapportsApi',

  // Tresorerie
  getComptesBancaires: 'tresorerieApi', createCompteBancaire: 'tresorerieApi', getTransactionsBancaires: 'tresorerieApi',
  importReleveBancaire: 'tresorerieApi', getRapprochementSuggestions: 'tresorerieApi', runRapprochementAuto: 'tresorerieApi', reconcilierTransaction: 'tresorerieApi'
};

const serviceClassMap = {
  authApi: 'AuthApiService',
  adminApi: 'AdminApiService',
  comptaApi: 'ComptaApiService',
  facturationApi: 'FacturationApiService',
  budgetApi: 'BudgetApiService',
  rapportsApi: 'RapportsApiService',
  tresorerieApi: 'TresorerieApiService'
};

function processDirectory(dir) {
  const files = fs.readdirSync(dir);
  for (const file of files) {
    const fullPath = path.join(dir, file);
    if (fs.statSync(fullPath).isDirectory()) {
      processDirectory(fullPath);
    } else if (fullPath.endsWith('.ts')) {
      processFile(fullPath);
    }
  }
}

function processFile(filePath) {
  let content = fs.readFileSync(filePath, 'utf8');
  if (!content.includes('ApiService') && !content.includes('this.api.')) return;

  let originalContent = content;

  // Find which methods are called
  const usedServices = new Set();
  const methodRegex = /this\.api\.([a-zA-Z0-9_]+)\(/g;
  let match;
  while ((match = methodRegex.exec(content)) !== null) {
    const methodName = match[1];
    const serviceName = methodMap[methodName];
    if (serviceName) {
      usedServices.add(serviceName);
    } else {
      console.warn(`Method ${methodName} not found in map for file ${filePath}`);
    }
  }

  if (usedServices.size > 0) {
    // Replace injects
    // Ex: private api = inject(ApiService);
    const injectRegex = /private\s+api\s*=\s*inject\(\s*ApiService\s*\)\s*;/g;
    const constructorRegex = /constructor\s*\(\s*(?:private\s+)?api\s*:\s*ApiService\s*(?:,\s*|\))/g;
    
    let injects = '';
    for (const s of usedServices) {
      injects += `private ${s} = inject(${serviceClassMap[s]});\n  `;
    }
    content = content.replace(injectRegex, injects.trim());

    // Replace method calls
    for (const [method, service] of Object.entries(methodMap)) {
      if (usedServices.has(service)) {
        const regex = new RegExp(`this\\.api\\.${method}\\(`, 'g');
        content = content.replace(regex, `this.${service}.${method}(`);
      }
    }
    
    // Also handle this.api as a reference (e.g. for getFecUrl)
    content = content.replace(/this\.api\.getFecUrl\(/g, 'this.rapportsApi.getFecUrl(');
  }

  // Update imports
  if (content !== originalContent || content.includes('ApiService')) {
    const importRegex = /import\s+\{[^}]*ApiService[^}]*\}\s+from\s+['"]([^'"]+)['"];?/g;
    
    content = content.replace(importRegex, (match, importPath) => {
      if (!match.includes('ApiService')) return match;
      
      let baseDir = importPath.replace(/\/api\.service$/, ''); // e.g. '../../services'
      if (baseDir.endsWith('/services')) {
          baseDir = baseDir + '/api';
      } else if (baseDir === '../services') {
          baseDir = '../services/api';
      } else if (baseDir === './services') {
          baseDir = './services/api';
      }
      
      if (usedServices.size === 0) {
          // It imported ApiService but didn't call known methods on this.api
          // Leave it or remove it? Let's just remove ApiService
          let newImport = match.replace(/ApiService\s*,?/, '');
          if (newImport.match(/import\s*\{\s*\}\s*from/)) return ''; // empty
          return newImport;
      }
      
      let newImports = '';
      for (const s of usedServices) {
        // e.g. AuthApiService -> auth-api.service
        const fileName = serviceClassMap[s].replace('ApiService', '-api.service').toLowerCase();
        newImports += `import { ${serviceClassMap[s]} } from '${baseDir}/${fileName}';\n`;
      }
      
      // If there were other things imported with ApiService, keep them
      const others = match.match(/import\s+\{([^}]+)\}/)[1].split(',').map(x=>x.trim()).filter(x=>x!=='ApiService' && x!=='');
      if (others.length > 0) {
          newImports += `import { ${others.join(', ')} } from '${importPath}';\n`;
      }
      
      return newImports.trim();
    });
  }
  
  // Quick fix for provideHttpClient interceptor if any
  if (filePath.includes('app.config.ts')) {
    content = content.replace(/ApiService/g, 'AuthApiService'); // fallback if needed
  }

  fs.writeFileSync(filePath, content, 'utf8');
  console.log(`Updated ${filePath}`);
}

processDirectory(srcDir);
