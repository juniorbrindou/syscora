const fs = require('fs');
const path = require('path');

const srcDir = path.join(__dirname, 'src', 'app');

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
  let originalContent = content;

  // Fix implicit any in subscribe blocks
  content = content.replace(/error:\s*\(\s*err\s*\)\s*=>/g, 'error: (err: any) =>');
  content = content.replace(/error:\s*\(\s*e\s*\)\s*=>/g, 'error: (e: any) =>');
  content = content.replace(/next:\s*\(\s*res\s*\)\s*=>/g, 'next: (res: any) =>');
  content = content.replace(/next:\s*\(\s*created\s*\)\s*=>/g, 'next: (created: any) =>');
  content = content.replace(/next:\s*\(\s*r\s*\)\s*=>/g, 'next: (r: any) =>');

  // Fix bad imports
  content = content.replace(/import\s*\{\s*Admin\s*\}\s*from\s*'[^']*admin-api\.service';/g, "import { AdminApiService } from '../../services/api/admin-api.service';");
  content = content.replace(/import\s*\{\s*Auth\s*\}\s*from\s*'[^']*auth-api\.service';/g, "import { AuthApiService } from '../../services/api/auth-api.service';");
  content = content.replace(/import\s*\{\s*Compta\s*\}\s*from\s*'[^']*compta-api\.service';/g, "import { ComptaApiService } from './api/compta-api.service';");
  content = content.replace(/import\s*\{\s*Facturation\s*\}\s*from\s*'[^']*facturation-api\.service';/g, "import { FacturationApiService } from '../../services/api/facturation-api.service';");
  content = content.replace(/import\s*\{\s*Budget\s*\}\s*from\s*'[^']*budget-api\.service';/g, "import { BudgetApiService } from '../../services/api/budget-api.service';");
  content = content.replace(/import\s*\{\s*Rapports\s*\}\s*from\s*'[^']*rapports-api\.service';/g, "import { RapportsApiService } from '../../services/api/rapports-api.service';");
  content = content.replace(/import\s*\{\s*Tresorerie\s*\}\s*from\s*'[^']*tresorerie-api\.service';/g, "import { TresorerieApiService } from '../../services/api/tresorerie-api.service';");

  if (content !== originalContent) {
    fs.writeFileSync(filePath, content, 'utf8');
    console.log(`Fixed ${filePath}`);
  }
}

processDirectory(srcDir);
