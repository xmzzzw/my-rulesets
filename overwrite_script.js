// ============================================================
// my-rulesets 覆写脚本（FlClash / Clash Verge Rev / Mihomo）
// ------------------------------------------------------------
// 前端可见策略（Self-hosted V2）：
//   Proxies / 应用组 / Direct / Final
//   🏠 自建节点
//   🏠 自建节点-自动
//   🖥 <Provider> · <Machine-ID>
//   🖥 <Provider> · <Machine-ID>-自动
//   国家分组 + 各 -自动
//
// 自建节点命名：<Provider> | <Machine-ID> | <Protocol>
// 例：DMIT | LAX-01 | Snell、Lisa | LAX-01 | HY2
// Provider / Machine-ID 只允许 ASCII 字母数字 . _ -；Protocol 必须在支持清单中。
// 自建节点不参与国家归类，也不会进入「🌍 其他地区」。
// 顶层/机器自动组都直接测试真实协议节点，不嵌套自动组。
// ============================================================
function main(config, profileName) {
  // A local bundle passes its own settings again on every subscription refresh.
  const local = profileName && typeof profileName === 'object' ? profileName : {};
  const dedicated = config['myrules-ai-dedicated'] === true ||
    local.aiDedicated === true;
  const privateNodes = local.privateProxies !== undefined
    ? local.privateProxies : config['myrules-private-proxies'];
  const preferences = local.aiPreferences !== undefined
    ? local.aiPreferences : config['myrules-ai-preferences'];
  const incoming = config.proxies === undefined ? [] : config.proxies;
  if (!Array.isArray(incoming) || (privateNodes !== undefined &&
      (!Array.isArray(privateNodes) || !privateNodes.length))) {
    throw new Error('Invalid subscription or private proxies');
  }
  const services = ['OpenAI', 'Claude', 'Gemini', 'Grok', 'Perplexity', 'Coding', 'Other'];
  const transports = {
    TCP: ['trojan', 'anytls', 'vless', 'vless-reality', 'ss', 'ss2022', 'snell', 'snell5', 'snell-v5'],
    QUIC: ['hy2', 'hysteria2', 'tuic', 'tuic-v5']
  };

  const PSEUDO_NODE_RE = /Traffic|Expire|流量|到期|剩余|套餐|官网|订阅|^Panel|^www\.|creamdata\.xyz|节点|主页/i;
  const SELF_ID_RE = /^[A-Za-z0-9][A-Za-z0-9._-]*$/;
  const SELF_PROTOCOL_RE = /^(?:ss|ssr|trojan|anytls|vmess|vless|hysteria2|hysteria|hy2|tuic|wireguard|snell|http|socks5|ss2022|snell5|snell-v5|tuic-v5|vless-reality)(?:\s|$)/i;
  const SELF_GROUP = '🏠 自建节点';
  const SELF_AUTO = '🏠 自建节点-自动';
  const TEST_URL = 'https://www.gstatic.com/generate_204';

  const countryPatterns = {
    '🇭🇰 香港': /香港|🇭🇰|(?:^|[^A-Za-z])HK(?:[^A-Za-z]|$)|Hong\s?Kong/i,
    '🇸🇬 新加坡': /新加坡|🇸🇬|(?:^|[^A-Za-z])SG(?:[^A-Za-z]|$)|Singapore/i,
    '🇯🇵 日本': /日本|🇯🇵|(?:^|[^A-Za-z])JP(?:[^A-Za-z]|$)|Japan/i,
    '🇺🇸 美国': /美国|🇺🇸|🇺🇲|(?:^|[^A-Za-z])US(?:[^A-Za-z]|$)|America/i,
    '🇨🇳 台湾': /台湾|🇨🇳|🇹🇼|(?:^|[^A-Za-z])TW(?:[^A-Za-z]|$)|Taiwan/i,
    '🇰🇷 韩国': /韩国|🇰🇷|(?:^|[^A-Za-z])KR(?:[^A-Za-z]|$)|Korea/i,
    '🇬🇧 英国': /英国|🇬🇧|(?:^|[^A-Za-z])(?:UK|GB)(?:[^A-Za-z]|$)|United\s?Kingdom/i,
    '🇩🇪 德国': /德国|🇩🇪|(?:^|[^A-Za-z])DE(?:[^A-Za-z]|$)|Germany/i,
    '🇦🇺 澳大利亚': /澳大利亚|澳洲|🇦🇺|(?:^|[^A-Za-z])AU(?:[^A-Za-z]|$)|Australia/i,
    '🇨🇦 加拿大': /加拿大|🇨🇦|(?:^|[^A-Za-z])CA(?:[^A-Za-z]|$)|Canada/i,
    '🇫🇷 法国': /法国|🇫🇷|(?:^|[^A-Za-z])FR(?:[^A-Za-z]|$)|France/i,
    '🇷🇺 俄罗斯': /俄罗斯|🇷🇺|(?:^|[^A-Za-z])RU(?:[^A-Za-z]|$)|Russia/i,
    '🇳🇱 荷兰': /荷兰|🇳🇱|(?:^|[^A-Za-z])NL(?:[^A-Za-z]|$)|Netherlands/i,
    '🇮🇳 印度': /🇮🇳|(?:^|[^A-Za-z])IN(?:[^A-Za-z]|$)|India|印度(?:[^尼]|$)/i,
    '🇹🇷 土耳其': /土耳其|🇹🇷|(?:^|[^A-Za-z])TR(?:[^A-Za-z]|$)|Turkey/i,
    '🇦🇪 阿联酋': /阿联酋|迪拜|🇦🇪|(?:^|[^A-Za-z])AE(?:[^A-Za-z]|$)|Dubai/i,
    '🇮🇹 意大利': /意大利|🇮🇹|(?:^|[^A-Za-z])IT(?:[^A-Za-z]|$)|Italy/i,
    '🇪🇸 西班牙': /西班牙|🇪🇸|(?:^|[^A-Za-z])ES(?:[^A-Za-z]|$)|Spain/i,
    '🇧🇷 巴西': /巴西|🇧🇷|(?:^|[^A-Za-z])BR(?:[^A-Za-z]|$)|Brazil/i,
    '🇲🇾 马来西亚': /马来西亚|🇲🇾|(?:^|[^A-Za-z])MY(?:[^A-Za-z]|$)|Malaysia/i,
    '🇻🇳 越南': /越南|🇻🇳|(?:^|[^A-Za-z])VN(?:[^A-Za-z]|$)|Vietnam/i,
    '🇹🇭 泰国': /泰国|🇹🇭|(?:^|[^A-Za-z])TH(?:[^A-Za-z]|$)|Thailand/i,
    '🇵🇭 菲律宾': /菲律宾|🇵🇭|(?:^|[^A-Za-z])PH(?:[^A-Za-z]|$)|Philippines/i,
    '🇮🇩 印尼': /印尼|印度尼西亚|🇮🇩|(?:^|[^A-Za-z])ID(?:[^A-Za-z]|$)|Indonesia/i,
    '🇲🇽 墨西哥': /墨西哥|🇲🇽|(?:^|[^A-Za-z])MX(?:[^A-Za-z]|$)|Mexico/i,
    '🇳🇿 新西兰': /新西兰|🇳🇿|(?:^|[^A-Za-z])NZ(?:[^A-Za-z]|$)|New\s?Zealand/i,
    '🇮🇪 爱尔兰': /爱尔兰|🇮🇪|(?:^|[^A-Za-z])IE(?:[^A-Za-z]|$)|Ireland/i,
    '🇸🇪 瑞典': /瑞典|🇸🇪|(?:^|[^A-Za-z])SE(?:[^A-Za-z]|$)|Sweden/i,
    '🇳🇴 挪威': /挪威|🇳🇴|(?:^|[^A-Za-z])NO(?:[^A-Za-z]|$)|Norway/i,
    '🇫🇮 芬兰': /芬兰|🇫🇮|(?:^|[^A-Za-z])FI(?:[^A-Za-z]|$)|Finland/i,
    '🇨🇭 瑞士': /瑞士|🇨🇭|(?:^|[^A-Za-z])CH(?:[^A-Za-z]|$)|Switzerland/i,
    '🇵🇱 波兰': /波兰|🇵🇱|(?:^|[^A-Za-z])PL(?:[^A-Za-z]|$)|Poland/i,
    '🇦🇷 阿根廷': /阿根廷|🇦🇷|(?:^|[^A-Za-z])AR(?:[^A-Za-z]|$)|Argentina/i,
    '🇪🇬 埃及': /埃及|🇪🇬|(?:^|[^A-Za-z])EG(?:[^A-Za-z]|$)|Egypt/i,
    '🇿🇦 南非': /南非|🇿🇦|(?:^|[^A-Za-z])ZA(?:[^A-Za-z]|$)|South\s?Africa/i,
    '🇺🇦 乌克兰': /乌克兰|🇺🇦|(?:^|[^A-Za-z])UA(?:[^A-Za-z]|$)|Ukraine/i,
    '🇵🇹 葡萄牙': /葡萄牙|🇵🇹|(?:^|[^A-Za-z])PT(?:[^A-Za-z]|$)|Portugal/i,
    '🇩🇰 丹麦': /丹麦|🇩🇰|(?:^|[^A-Za-z])DK(?:[^A-Za-z]|$)|Denmark/i,
    '🇧🇪 比利时': /比利时|🇧🇪|(?:^|[^A-Za-z])BE(?:[^A-Za-z]|$)|Belgium/i,
    '🇦🇹 奥地利': /奥地利|🇦🇹|(?:^|[^A-Za-z])AT(?:[^A-Za-z]|$)|Austria/i,
    '🇭🇺 匈牙利': /匈牙利|🇭🇺|(?:^|[^A-Za-z])HU(?:[^A-Za-z]|$)|Hungary/i,
    '🇨🇿 捷克': /捷克|🇨🇿|(?:^|[^A-Za-z])CZ(?:[^A-Za-z]|$)|Czech/i,
    '🇬🇷 希腊': /希腊|🇬🇷|(?:^|[^A-Za-z])GR(?:[^A-Za-z]|$)|Greece/i,
    '🇮🇱 以色列': /以色列|🇮🇱|(?:^|[^A-Za-z])IL(?:[^A-Za-z]|$)|Israel/i,
    '🇨🇱 智利': /智利|🇨🇱|(?:^|[^A-Za-z])CL(?:[^A-Za-z]|$)|Chile/i,
    '🇨🇴 哥伦比亚': /哥伦比亚|🇨🇴|(?:^|[^A-Za-z])CO(?:[^A-Za-z]|$)|Colombia/i,
    '🇵🇪 秘鲁': /秘鲁|🇵🇪|(?:^|[^A-Za-z])PE(?:[^A-Za-z]|$)|Peru/i
  };

  function parseSelfHostedName(name) {
    if (typeof name !== 'string') return null;
    const parts = name.split('|').map(part => part.trim());
    if (parts.length !== 3) return null;
    const [provider, machine, protocol] = parts;
    if (!SELF_ID_RE.test(provider) || !SELF_ID_RE.test(machine) || !SELF_PROTOCOL_RE.test(protocol)) return null;
    return {
      provider,
      machine,
      protocol,
      node: name,
      groupName: `🖥 ${provider} · ${machine}`,
      autoName: `🖥 ${provider} · ${machine}-自动`
    };
  }

  const selfHostedNodes = [];
  const machineMap = new Map();
  const countryNodes = { '🌍 其他地区': [] };

  // Re-applying a local overlay must be safe. Never let a changed endpoint
  // silently claim the name of a trusted private proxy.
  function sameNode(a, b) {
    if (a === b) return true;
    if (!a || !b || typeof a !== 'object' || typeof b !== 'object' ||
        Array.isArray(a) !== Array.isArray(b)) return false;
    const keys = Object.keys(a);
    return keys.length === Object.keys(b).length && keys.every(k =>
      Object.prototype.hasOwnProperty.call(b, k) && sameNode(a[k], b[k]));
  }
  const seen = new Map();
  const nodes = [];
  const trusted = privateNodes || [];
  const combined = trusted.concat(incoming);
  for (let index = 0; index < combined.length; index++) {
    const node = combined[index];
    const name = node && node.name;
    if (typeof name !== 'string' || !name.trim() || /[\x00-\x1f\x7f]/.test(name)) {
      throw new Error('Invalid node name');
    }
    const self = parseSelfHostedName(name);
    if (index < trusted.length && (!self || PSEUDO_NODE_RE.test(name))) {
      throw new Error('Invalid private proxy');
    }
    if (seen.has(name)) {
      if (!sameNode(seen.get(name), node)) throw new Error('Conflicting duplicate node name');
      continue;
    }
    seen.set(name, node);
    nodes.push(node);
    if (PSEUDO_NODE_RE.test(name)) continue;
    if (self) {
      selfHostedNodes.push(name);
      const key = `${self.provider}|${self.machine}`;
      if (!machineMap.has(key)) {
        machineMap.set(key, {
          provider: self.provider,
          machine: self.machine,
          groupName: self.groupName,
          autoName: self.autoName,
          tokens: new Map(),
          nodes: []
        });
      }
      machineMap.get(key).tokens.set(name, self.protocol.split(/\s+/)[0].toLowerCase());
      machineMap.get(key).nodes.push(name);
      continue;
    }

    let matched = '🌍 其他地区';
    for (const [country, regex] of Object.entries(countryPatterns)) {
      if (regex.test(name)) { matched = country; break; }
    }
    // Allocate on first sight so singletons join Other in Surge input order.
    if (!countryNodes[matched]) countryNodes[matched] = [];
    countryNodes[matched].push(name);
  }

  // 任一国家 >=2 节点时建立独立国家组；单节点国家并入「其他地区」。
  for (const [country, list] of Object.entries(countryNodes)) {
    if (country === '🌍 其他地区') continue;
    if (list.length < 2) {
      countryNodes['🌍 其他地区'].push(...list);
      delete countryNodes[country];
    }
  }

  // Match Surge independently of node counts and regex precedence.
  const regionOrder = '香港 日本 新加坡 美国 台湾 德国 英国 荷兰 法国 加拿大 韩国 澳大利亚 印度 俄罗斯 土耳其'.split(' ');
  const regionRank = name => {
    const rank = regionOrder.indexOf(name.split(' ')[1]);
    return rank < 0 ? regionOrder.length : rank;
  };
  const countryGroupNames = Object.keys(countryNodes)
    .filter(country => country !== '🌍 其他地区')
    .sort((a, b) => regionRank(a) - regionRank(b) || (a < b ? -1 : a > b ? 1 : 0));

  if (countryNodes['🌍 其他地区'].length > 0) {
    countryGroupNames.push('🌍 其他地区');
  } else {
    delete countryNodes['🌍 其他地区'];
  }

  const machines = Array.from(machineMap.values());
  const hasSelfHosted = selfHostedNodes.length > 0;
  const machineGroupNames = machines.map(machine => machine.groupName);
  const selfRef = hasSelfHosted ? [SELF_GROUP] : [];
  const routeGroups = dedicated
    ? (countryGroupNames.length ? countryGroupNames : ['REJECT']).concat(selfRef)
    : selfRef.concat(countryGroupNames);
  const groups = [];

  if (!routeGroups.length || (local.requireAirport && !countryGroupNames.length)) {
    throw new Error('No usable subscription nodes');
  }
  groups.push({ name: 'Proxies', type: 'select', proxies: routeGroups.concat(machineGroupNames) });

  const appGroups = [
    'AI', 'Netflix', 'HBO', 'DisneyPlus', 'YouTube', 'Bahamut', 'Bilibili',
    'MyTVSuper', 'Telegram', 'Crypto', 'Steam', 'Epic', 'Xbox',
    'PlayStation', 'Microsoft', 'Scholar', 'Apple', 'Google', 'Tiktok'
  ];

  for (const app of appGroups) {
    let members;
    if (app === 'AI' && dedicated) {
      members = machineGroupNames.concat(selfRef, ['Proxies', '🎯Direct'], countryGroupNames);
      groups.push({ name: app, type: 'select', proxies: members });
      for (const service of services) {
        groups.push({
          name: `AI · ${service}`, type: 'select',
          proxies: ['AI'].concat(members, selfHostedNodes)
        });
      }
      continue;
    }
    if (app === 'AI' && hasSelfHosted) {
      members = [SELF_GROUP, 'Proxies', '🎯Direct'].concat(countryGroupNames);
    } else {
      members = ['Proxies', '🎯Direct'].concat(hasSelfHosted ? [SELF_GROUP] : []).concat(countryGroupNames);
    }
    groups.push({ name: app, type: 'select', proxies: members.concat(machineGroupNames) });
  }

  groups.push({ name: '🎯Direct', type: 'select', proxies: ['DIRECT', 'Proxies'] });
  groups.push({
    name: '✈️Final',
    type: 'select',
    proxies: ['Proxies', '🎯Direct'].concat(selfRef, countryGroupNames, machineGroupNames)
  });

  // Self-hosted V2：只暴露「总组 + 机器组」，Provider 不单独占一层。
  if (hasSelfHosted) {
    groups.push({
      name: SELF_GROUP,
      type: 'select',
      proxies: [SELF_AUTO].concat(machineGroupNames)
    });
    groups.push({
      name: SELF_AUTO,
      type: 'url-test',
      proxies: selfHostedNodes,
      url: TEST_URL,
      interval: 300,
      tolerance: 100
    });

    for (const machine of machines) {
      const tests = new Map([[machine.autoName, machine.nodes]]);
      let choices = [machine.autoName].concat(machine.nodes);
      if (dedicated) {
        for (const [kind, tokens] of Object.entries(transports)) {
          const members = machine.nodes.filter(n => tokens.includes(machine.tokens.get(n)));
          if (members.length) tests.set(`${machine.groupName}-${kind} 自动`, members);
        }
        const first = machine.nodes.find(n => machine.tokens.get(n) === 'trojan') || machine.nodes[0];
        choices = Array.from(tests.keys()).concat(first, machine.nodes.filter(n => n !== first));
      }
      groups.push({ name: machine.groupName, type: 'select', proxies: choices });
      for (const [name, proxies] of tests) {
        groups.push({ name, type: 'url-test', proxies, url: TEST_URL, interval: 300, tolerance: 100 });
      }
    }
  }

  for (const country of countryGroupNames) {
    const nodeList = countryNodes[country] || [];
    if (!nodeList.length) continue;
    groups.push({ name: country, type: 'select', proxies: [`${country}-自动`].concat(nodeList) });
    groups.push({
      name: `${country}-自动`,
      type: 'url-test',
      proxies: nodeList,
      url: TEST_URL,
      interval: 300,
      tolerance: 100
    });
  }

  if (groups.some(group => seen.has(group.name))) throw new Error('Node and group names conflict');
  if (preferences !== undefined) {
    // Some clients continue with a plain subscription when an override throws.
    // An optional default disappearing should not disable our rules.
    let skipped = !preferences || typeof preferences !== 'object' || Array.isArray(preferences);
    const allowed = ['AI'].concat(services.map(service => `AI · ${service}`));
    for (const [name, preferred] of (skipped ? [] : Object.entries(preferences))) {
      const target = groups.find(g => g.name === name);
      if (!allowed.includes(name) || !target || !target.proxies.includes(preferred)) {
        skipped = true;
        continue;
      }
      target.proxies = [preferred].concat(target.proxies.filter(p => p !== preferred));
    }
    if (skipped && typeof console !== 'undefined' && typeof console.warn === 'function') {
      console.warn('MyRules: invalid or unavailable AI preference skipped; standard choices retained.');
    }
  }
  // Display Proxies first, retaining the original default (including DIRECT).
  for (const group of groups) {
    if (group.type === 'select' && group.proxies.indexOf('Proxies') > 0) {
      group['default-selected'] = group.proxies[0];
      group.proxies = ['Proxies'].concat(group.proxies.filter(p => p !== 'Proxies'));
    }
  }
  const ruleProviders = {};
  const ruleSetUrl = 'https://raw.githubusercontent.com/xmzzzw/my-rulesets/main/clash/';
  const ruleSets = [
    ['nexitallyy_Extra_CN_3.list', '🎯Direct'],
    ['blackmatrix7_GlobalScholar.list', 'Scholar'],
    ['blackmatrix7_myTVSUPER.list', 'MyTVSuper'],
    ['nexitallyy_Extra_Crypto.list', 'Crypto'],
    ['nexitallyy_Extra_AI.list', 'AI'],
    ['blackmatrix7_Google.list', 'Google'],
    ['ACL4SSR_YouTube.list', 'YouTube'],
    ['blackmatrix7_GameDownload.list', '🎯Direct'],
    ['ACL4SSR_LocalAreaNetwork.list', '🎯Direct'],
    ['ACL4SSR_ChinaCompanyIp.list', '🎯Direct'],
    ['HotKids_Netflix.list', 'Netflix'],
    ['ACL4SSR_Telegram.list', 'Telegram'],
    ['blackmatrix7_Steam.list', 'Steam'],
    ['blackmatrix7_Epic.list', 'Epic'],
    ['blackmatrix7_Xbox.list', 'Xbox'],
    ['blackmatrix7_PlayStation.list', 'PlayStation'],
    ['HotKids_HBO_Max.list', 'HBO'],
    ['blackmatrix7_HBOUSA.list', 'HBO'],
    ['blackmatrix7_HBOHK.list', 'HBO'],
    ['naiixi_DisneyPlus.list', 'DisneyPlus'],
    ['ACL4SSR_Bahamut.list', 'Bahamut'],
    ['HotKids_Bilibili.list', 'Bilibili'],
    ['ACL4SSR_Microsoft.list', 'Microsoft'],
    ['ACL4SSR_Apple.list', 'Apple'],
    ['blackmatrix7_TikTok.list', 'Tiktok'],
    ['ACL4SSR_ProxyLite.list', 'Proxies'],
    ['blackmatrix7_Facebook.list', 'Proxies'],
    ['nexitallyy_Extra_Proxies.list', 'Proxies'],
    ['blackmatrix7_Twitter.list', 'Proxies'],
    ['naiixi_Extra_CN.list', '🎯Direct'],
    ['naiixi_Extra_CN_2.list', '🎯Direct'],
    ['blackmatrix7_WeChat.list', '🎯Direct']
  ];

  const rules = [
    'DST-PORT,123,🎯Direct',
    'DOMAIN-SUFFIX,jsdelivr.net,🎯Direct',
    'DOMAIN-SUFFIX,creamdata.xyz,🎯Direct'
  ];

  function addRuleSet(providerName, file, policy) {
    ruleProviders[providerName] = {
      type: 'http',
      behavior: 'classical',
      format: 'text',
      url: ruleSetUrl + file,
      path: `./providers/${file}`,
      interval: 43200
    };
    rules.push(`RULE-SET,${providerName},${policy}`);
  }

  addRuleSet('provider_app_direct', 'AppDirect.list', '🎯Direct');
  addRuleSet('provider_app_crypto', 'AppCrypto.list', 'Crypto');
  // Move the narrower YouTube rules first without renumbering providers.
  const ordered = ruleSets.map(([file, policy], idx) => [file, policy, idx]);
  [ordered[5], ordered[6]] = [ordered[6], ordered[5]];
  ordered.forEach(([file, policy, idx]) => {
    if (file === 'blackmatrix7_TikTok.list') {
      addRuleSet('provider_douyin', 'DouyinDirect.list', '🎯Direct');
    }
    if (dedicated && policy === 'AI') {
      services.forEach(service => addRuleSet(`ai_${service}`, `AI_${service}.list`, `AI · ${service}`));
    } else {
      addRuleSet(`provider_${idx}`, file, policy);
    }
  });

  rules.push('GEOIP,CN,🎯Direct,no-resolve');
  rules.push('MATCH,✈️Final');

  if (config.dns && Array.isArray(config.dns['proxy-server-nameserver'])) {
    const hasLoop = config.dns['proxy-server-nameserver'].some(s => /127\.0\.0\.1|localhost/i.test(String(s)));
    if (hasLoop) {
      const publicDnsRe = /^(?:https?|tls|quic):\/\/(?:(?:dns|dot|doh)\.(?:alidns\.com|pub|google|quad9\.net|opendns\.com)|cloudflare-dns\.com|223\.[56]\.[56]\.[56]|119\.29\.29\.29|114\.114\.114\.114|1\.1\.1\.1|1\.0\.0\.1|8\.8\.[84]\.[84])(?::\d+)?(?:\/|$)/i;
      const cands = [
        ...config.dns['proxy-server-nameserver'],
        ...(Array.isArray(config.dns.nameserver) ? config.dns.nameserver : [])
      ].map(String);
      const privateDoh = Array.from(new Set(cands.filter(
        s => /^(?:https|tls|quic):\/\//i.test(s) && !/127\.0\.0\.1|localhost/i.test(s) && !publicDnsRe.test(s)
      ).map(s => (s.includes('#') ? s : `${s}#DIRECT`))));
      config.dns['proxy-server-nameserver'] = privateDoh.length > 0 ? privateDoh : [
        '223.5.5.5',
        '119.29.29.29',
        'https://dns.alidns.com/dns-query',
        'https://doh.pub/dns-query'
      ];
      if (privateDoh.length > 0 && config.hosts && typeof config.hosts === 'object') {
        config.dns['nameserver-policy'] = config.dns['nameserver-policy'] || {};
        const hostAliases = {};
        for (const [k, v] of Object.entries(config.hosts)) {
          if (k.endsWith('.lan')) continue;
          const vals = (Array.isArray(v) ? v : [v]).map(String);
          const firstTarget = vals[0] || '';
          if (k.includes('.') && firstTarget.includes('.') && !/^\d+(?:\.\d+){3}$/.test(firstTarget) && !firstTarget.includes(':')) {
            hostAliases[k] = firstTarget;
          }
          const targets = [k, ...vals].filter(
            t => t.includes('.') && !/^\d+(?:\.\d+){3}$/.test(t) && !t.includes(':')
          );
          for (const domain of targets) {
            config.dns['nameserver-policy'][domain] = privateDoh;
          }
        }
        if (Object.keys(hostAliases).length > 0) {
          nodes.forEach(node => {
            if (node && typeof node.server === 'string' && hostAliases[node.server]) {
              node.server = hostAliases[node.server];
            }
          });
        }
      }
    }
  }

  delete config['myrules-ai-dedicated'];
  delete config['myrules-private-proxies'];
  delete config['myrules-ai-preferences'];
  config.proxies = nodes;
  config['proxy-groups'] = groups;
  config['rule-providers'] = ruleProviders;
  config.rules = rules;
  return config;
}
