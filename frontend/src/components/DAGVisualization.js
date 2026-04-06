import React, { useEffect, useRef, useCallback } from 'react';
import * as d3 from 'd3';
import './DAGVisualization.css';

function DAGVisualization({ data }) {
  const svgRef = useRef(null);
  const containerRef = useRef(null);

  const renderDAG = useCallback(() => {
    if (!data || !data.nodes || data.nodes.length === 0) return;

    const container = containerRef.current;
    const width = container.clientWidth;
    const height = Math.max(500, data.nodes.length * 80);

    d3.select(svgRef.current).selectAll('*').remove();

    const svg = d3.select(svgRef.current)
      .attr('width', width)
      .attr('height', height);

    const g = svg.append('g');

    // Zoom behavior
    const zoom = d3.zoom()
      .scaleExtent([0.3, 3])
      .on('zoom', (event) => g.attr('transform', event.transform));
    svg.call(zoom);

    // Compute layout using topological sort
    const levels = computeLevels(data.nodes, data.edges);
    const nodePositions = layoutNodes(levels, width, height);

    // Arrow marker
    svg.append('defs').append('marker')
      .attr('id', 'arrowhead')
      .attr('viewBox', '0 -5 10 10')
      .attr('refX', 20)
      .attr('refY', 0)
      .attr('markerWidth', 8)
      .attr('markerHeight', 8)
      .attr('orient', 'auto')
      .append('path')
      .attr('d', 'M0,-5L10,0L0,5')
      .attr('fill', '#6c63ff');

    // Render edges
    const linkGen = d3.linkHorizontal()
      .x(d => d.x)
      .y(d => d.y);

    data.edges.forEach(edge => {
      const source = nodePositions[edge.source];
      const target = nodePositions[edge.target];
      if (!source || !target) return;

      g.append('path')
        .attr('d', linkGen({
          source: { x: source.x + 90, y: source.y + 25 },
          target: { x: target.x - 10, y: target.y + 25 }
        }))
        .attr('fill', 'none')
        .attr('stroke', '#4a4a6a')
        .attr('stroke-width', 2)
        .attr('marker-end', 'url(#arrowhead)')
        .attr('opacity', 0)
        .transition()
        .duration(600)
        .attr('opacity', 0.7);

      if (edge.label) {
        const midX = (source.x + 90 + target.x - 10) / 2;
        const midY = (source.y + target.y + 50) / 2;
        g.append('text')
          .attr('x', midX)
          .attr('y', midY - 8)
          .attr('text-anchor', 'middle')
          .attr('fill', '#8a8aaa')
          .attr('font-size', '10px')
          .text(edge.label);
      }
    });

    // Render nodes
    const nodeGroups = g.selectAll('.node')
      .data(data.nodes)
      .enter()
      .append('g')
      .attr('class', 'dag-node')
      .attr('transform', d => {
        const pos = nodePositions[d.id];
        return pos ? `translate(${pos.x}, ${pos.y})` : 'translate(0,0)';
      })
      .style('cursor', 'pointer')
      .attr('opacity', 0);

    nodeGroups.transition()
      .duration(500)
      .delay((d, i) => i * 80)
      .attr('opacity', 1);

    // Node background
    nodeGroups.append('rect')
      .attr('width', 180)
      .attr('height', 50)
      .attr('rx', 8)
      .attr('fill', d => d.metadata?.color || '#757575')
      .attr('fill-opacity', 0.15)
      .attr('stroke', d => d.metadata?.color || '#757575')
      .attr('stroke-width', 2);

    // Type indicator
    nodeGroups.append('rect')
      .attr('width', 4)
      .attr('height', 50)
      .attr('rx', 2)
      .attr('fill', d => d.metadata?.color || '#757575');

    // Node label
    nodeGroups.append('text')
      .attr('x', 16)
      .attr('y', 20)
      .attr('fill', '#e8e8f0')
      .attr('font-size', '12px')
      .attr('font-weight', '600')
      .text(d => truncateText(d.label, 20));

    // Node type
    nodeGroups.append('text')
      .attr('x', 16)
      .attr('y', 38)
      .attr('fill', '#a0a0b8')
      .attr('font-size', '10px')
      .text(d => d.type);

    // Tooltip on hover
    nodeGroups.on('mouseenter', function(event, d) {
      d3.select(this).select('rect').attr('stroke-width', 3);
      showTooltip(g, event, d, nodePositions);
    }).on('mouseleave', function() {
      d3.select(this).select('rect').attr('stroke-width', 2);
      g.selectAll('.tooltip').remove();
    });

    // Center the graph
    const initialTransform = d3.zoomIdentity.translate(40, 40).scale(0.9);
    svg.call(zoom.transform, initialTransform);
  }, [data]);

  useEffect(() => {
    renderDAG();
    const handleResize = () => renderDAG();
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, [renderDAG]);

  if (!data || !data.nodes || data.nodes.length === 0) {
    return (
      <div className="dag-empty">
        <p>No pipeline data to visualize</p>
      </div>
    );
  }

  return (
    <div className="dag-container" ref={containerRef}>
      <div className="dag-legend">
        {getUniqueTypes(data.nodes).map(({ type, color }) => (
          <div key={type} className="legend-item">
            <span className="legend-dot" style={{ background: color }} />
            <span>{type}</span>
          </div>
        ))}
      </div>
      <svg ref={svgRef} className="dag-svg" />
    </div>
  );
}

function computeLevels(nodes, edges) {
  const inDegree = {};
  const adj = {};
  const levels = {};

  nodes.forEach(n => {
    inDegree[n.id] = 0;
    adj[n.id] = [];
  });

  edges.forEach(e => {
    if (inDegree[e.target] !== undefined) {
      inDegree[e.target]++;
    }
    if (adj[e.source]) {
      adj[e.source].push(e.target);
    }
  });

  const queue = [];
  Object.keys(inDegree).forEach(id => {
    if (inDegree[id] === 0) {
      queue.push(id);
      levels[id] = 0;
    }
  });

  while (queue.length > 0) {
    const node = queue.shift();
    (adj[node] || []).forEach(next => {
      levels[next] = Math.max(levels[next] || 0, levels[node] + 1);
      inDegree[next]--;
      if (inDegree[next] === 0) {
        queue.push(next);
      }
    });
  }

  // Handle nodes not reached (cycles or disconnected)
  nodes.forEach(n => {
    if (levels[n.id] === undefined) {
      levels[n.id] = 0;
    }
  });

  return levels;
}

function layoutNodes(levels, width, _height) {
  const positions = {};
  const levelGroups = {};

  Object.entries(levels).forEach(([id, level]) => {
    if (!levelGroups[level]) levelGroups[level] = [];
    levelGroups[level].push(id);
  });

  const xSpacing = Math.max(250, width / (Object.keys(levelGroups).length + 1));
  const ySpacing = 80;

  Object.entries(levelGroups).forEach(([level, nodeIds]) => {
    const lvl = parseInt(level);
    nodeIds.forEach((id, idx) => {
      positions[id] = {
        x: lvl * xSpacing + 60,
        y: idx * ySpacing + 40,
      };
    });
  });

  return positions;
}

function showTooltip(g, event, d, positions) {
  const pos = positions[d.id];
  if (!pos) return;

  const tooltipG = g.append('g').attr('class', 'tooltip');
  const padding = 10;
  const lines = [
    `Name: ${d.label}`,
    `Type: ${d.metadata?.full_type || d.type}`,
  ];
  if (d.metadata?.inputs?.length) {
    lines.push(`Inputs: ${d.metadata.inputs.join(', ')}`);
  }
  if (d.metadata?.outputs?.length) {
    lines.push(`Outputs: ${d.metadata.outputs.join(', ')}`);
  }

  const bgWidth = 240;
  const bgHeight = lines.length * 18 + padding * 2;

  tooltipG.append('rect')
    .attr('x', pos.x + 190)
    .attr('y', pos.y)
    .attr('width', bgWidth)
    .attr('height', bgHeight)
    .attr('rx', 6)
    .attr('fill', '#252545')
    .attr('stroke', '#4a4a6a')
    .attr('stroke-width', 1);

  lines.forEach((line, i) => {
    tooltipG.append('text')
      .attr('x', pos.x + 200)
      .attr('y', pos.y + padding + 14 + i * 18)
      .attr('fill', '#e8e8f0')
      .attr('font-size', '11px')
      .text(line);
  });
}

function truncateText(text, maxLen) {
  return text.length > maxLen ? text.substring(0, maxLen) + '...' : text;
}

function getUniqueTypes(nodes) {
  const seen = new Set();
  return nodes.reduce((acc, node) => {
    if (!seen.has(node.type)) {
      seen.add(node.type);
      acc.push({ type: node.type, color: node.metadata?.color || '#757575' });
    }
    return acc;
  }, []);
}

export default DAGVisualization;
