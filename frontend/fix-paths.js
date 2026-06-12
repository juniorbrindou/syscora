const fs = require('fs');
const path = require('path');

const srcDir = path.join(__dirname, 'src', 'app');
const servicesApiDir = path.join(srcDir, 'services', 'api');

const servicesToFix = [
  'AdminApiService', 'AuthApiService', 'ComptaApiService', 
  'FacturationApiService', 'BudgetApiService', 'RapportsApiService', 
  'TresorerieApiService'
];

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

  // For each service, find the import and replace its path
  for (const service of servicesToFix) {
    const regex = new RegExp(`import\\s*\\{\\s*${service}\\s*\\}\\s*from\\s*['"]([^'"]+)['"];`, 'g');
    
    content = content.replace(regex, (match, currentPath) => {
      // Compute correct relative path
      let relPath = path.relative(path.dirname(filePath), servicesApiDir).replace(/\\/g, '/');
      if (!relPath.startsWith('.')) relPath = './' + relPath;
      
      const fileName = service.replace('ApiService', '-api.service').toLowerCase();
      return `import { ${service} } from '${relPath}/${fileName}';`;
    });
  }

  // Also fix implicit any on multiple parameters if any
  content = content.replace(/error:\s*\(\s*err\s*\)\s*=>/g, 'error: (err: any) =>');
  content = content.replace(/error:\s*\(\s*e\s*\)\s*=>/g, 'error: (e: any) =>');
  content = content.replace(/next:\s*\(\s*res\s*\)\s*=>/g, 'next: (res: any) =>');
  content = content.replace(/next:\s*\(\s*created\s*\)\s*=>/g, 'next: (created: any) =>');
  content = content.replace(/next:\s*\(\s*r\s*\)\s*=>/g, 'next: (r: any) =>');
  content = content.replace(/next:\s*\(\s*exec\s*\)\s*=>/g, 'next: (exec: any) =>');
  content = content.replace(/next:\s*\(\s*d\s*\)\s*=>/g, 'next: (d: any) =>');
  content = content.replace(/subscribe\(\s*c\s*=>/g, 'subscribe((c: any) =>');
  content = content.replace(/subscribe\(\s*a\s*=>/g, 'subscribe((a: any) =>');
  content = content.replace(/\.filter\(\s*x\s*=>/g, '.filter((x: any) =>');
  content = content.replace(/\.filter\(\s*c\s*=>/g, '.filter((c: any) =>');

  if (content !== originalContent) {
    fs.writeFileSync(filePath, content, 'utf8');
    console.log(`Fixed paths in ${filePath}`);
  }
}

processDirectory(srcDir);
